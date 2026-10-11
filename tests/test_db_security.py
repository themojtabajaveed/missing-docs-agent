"""Database-level guarantees checked against the real runtime roles. Part of: make test-isolation
(structure of the roles and policies, deployment separation, actor recording, audit content, revocation and MFA enforced by the database itself)."""
import datetime as dt, uuid
import psycopg2, pytest
import mda_support as M
from mdb import seed, session as S
from mdb.store import LocalObjectStore
from test_isolation import db, snapshot, TA, TB, A, B, A_CLIENT, B_CLIENT, A_JOB, NOW

ALL_ROLES = ("mda_owner", "mda_authenticator", "mda_authenticated", "mda_anon", "mda_service", "mda_policy", "mda_audit")
RUNTIME = ("mda_authenticator", "mda_authenticated", "mda_anon", "mda_service")


def q(env, sql, *p):
    c = env.admin()
    try:
        with c.cursor() as cur: cur.execute(sql, p or None); return cur.fetchall()
    finally: c.close()


# ================================================================================================ roles and policy structure
def test_no_role_is_privileged(env):
    rows = q(env, "SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls, rolcanlogin, rolinherit FROM pg_roles WHERE rolname = ANY(%s) ORDER BY 1", list(ALL_ROLES))
    assert [r[0] for r in rows] == sorted(ALL_ROLES)
    for name, sup, crole, cdb, repl, bypass, login, inherit in rows:
        assert not (sup or crole or cdb or repl or bypass), f"{name} has a privileged attribute"
    login = {r[0] for r in rows if r[6]}
    assert login == {"mda_authenticator", "mda_service"}, f"only the API login and the service login may log in, got {login}"
    assert dict((r[0], r[7]) for r in rows)["mda_authenticator"] is False, "the API login must be NOINHERIT"


def test_the_api_login_has_no_privileges_of_its_own(env):
    """mda_authenticator can only SET ROLE to the two runtime roles; on its own it can touch nothing."""
    for t in ("tenants", "users", "memberships", "clients", "jobs", "storage_objects", "audit_events", "deployment"):
        assert q(env, "SELECT has_table_privilege('mda_authenticator', %s, 'SELECT') OR has_table_privilege('mda_authenticator', %s, 'INSERT') OR has_table_privilege('mda_authenticator', %s, 'UPDATE') OR has_table_privilege('mda_authenticator', %s, 'DELETE')", *([f"mda.{t}"] * 4)) == [(False,)], t
    assert q(env, "SELECT has_schema_privilege('mda_authenticator', 'mda', 'USAGE')") == [(False,)]
    c = env.conn("mda_authenticator")
    try:
        c.autocommit = True
        with c.cursor() as cur:
            for r in ("mda_owner", "mda_service", "mda_policy", "mda_audit"):
                with pytest.raises(psycopg2.Error) as ei: cur.execute(f"SET ROLE {r}")
                assert ei.value.pgcode == "42501", f"mda_authenticator must not be able to become {r}"
            cur.execute("SET ROLE mda_authenticated"); cur.execute("RESET ROLE")
            with pytest.raises(psycopg2.Error): cur.execute("SELECT count(*) FROM mda.clients")
    finally: c.close()


def test_runtime_roles_own_nothing_and_public_has_nothing(env):
    owners = q(env, "SELECT DISTINCT relowner::regrole::text FROM pg_class WHERE relnamespace = 'mda'::regnamespace")
    assert {r[0] for r in owners} == {"mda_owner"}
    fn_owners = {r[0]: r[1] for r in q(env, "SELECT proname, proowner::regrole::text FROM pg_proc WHERE pronamespace = 'mda'::regnamespace")}
    assert fn_owners["actor_role"] == fn_owners["actor_is_service"] == "mda_policy"
    assert fn_owners["audit_row"] == fn_owners["record_event"] == "mda_audit"
    assert not [n for n, o in fn_owners.items() if o in RUNTIME]
    public_tbl = q(env, "SELECT c.relname FROM pg_class c, aclexplode(c.relacl) a WHERE c.relnamespace = 'mda'::regnamespace AND a.grantee = 0")
    assert public_tbl == [], "PUBLIC must hold no privileges on any table"
    public_fn = q(env, "SELECT p.proname FROM pg_proc p, aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a WHERE p.pronamespace = 'mda'::regnamespace AND a.grantee = 0")
    assert public_fn == [], "PUBLIC must not be able to execute any function"
    assert q(env, "SELECT has_schema_privilege('mda_anon', 'mda', 'USAGE')") == [(False,)]
    assert q(env, "SELECT has_database_privilege('public', current_database(), 'CONNECT')") == [(False,)]


def test_every_table_in_the_schema_forces_row_level_security_and_has_policies(env):
    rows = q(env, "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity, (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) FROM pg_class c WHERE c.relnamespace = 'mda'::regnamespace AND c.relkind IN ('r','p') ORDER BY 1")
    assert {r[0] for r in rows} == {"audit_events", "clients", "deployment", "jobs", "memberships", "storage_objects", "tenants", "users"}
    for name, rls, force, n in rows:
        assert rls and force, f"{name}: row-level security must be enabled AND forced"
        assert n >= 2, f"{name}: expected explicit policies, found {n}"
    tenant_tables = [r[0] for r in q(env, "SELECT table_name FROM information_schema.columns WHERE table_schema = 'mda' AND column_name = 'tenant_id' ORDER BY 1")]
    assert tenant_tables == ["audit_events", "clients", "jobs", "memberships", "storage_objects"]


def test_security_definer_functions_pin_search_path_and_belong_to_the_narrow_definer_roles(env):
    """A SECURITY DEFINER function without a pinned search_path can be hijacked by a schema or operator the caller controls."""
    rows = q(env, """SELECT p.proname, pg_get_userbyid(p.proowner), p.proconfig FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                     WHERE n.nspname = 'mda' AND p.prosecdef ORDER BY 1""")
    names = {r[0]: r for r in rows}
    assert set(names) == {"actor_role", "actor_is_service", "audit_row", "record_event"}, sorted(names)
    for name, (_, owner, config) in names.items():
        assert config and any(c.startswith("search_path=pg_catalog, mda") or c.startswith("search_path=pg_catalog,mda") for c in config), f"{name} does not pin search_path: {config}"
        assert owner == ("mda_policy" if name in ("actor_role", "actor_is_service") else "mda_audit"), (name, owner)
    invoker = q(env, "SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'mda' AND NOT p.prosecdef AND p.proname IN ('actor_role','actor_is_service','audit_row','record_event')")
    assert invoker == [(0,)]


def test_triggers_refuse_identity_column_changes_even_when_column_grants_would_allow_them(env):
    """The column grants already block these updates for the runtime roles; the trigger is the second barrier and must hold on its own (checked as the superuser,
    who ignores grants, with a session actor set)."""
    a = seed.user_id(A, "admin")
    for col, val in (("tenant_id", str(TB)), ("created_by", str(a)), ("created_at", "2000-01-01"), ("id", str(uuid.uuid4()))):
        c = env.admin()
        try:
            c.autocommit = False; cur = c.cursor()
            cur.execute("SELECT set_config('app.actor_id', %s, true)", (str(a),))
            cur.execute("SAVEPOINT s")
            with pytest.raises(psycopg2.Error) as ei: cur.execute(f"UPDATE mda.clients SET {col} = %s::{'uuid' if col != 'created_at' else 'timestamptz'} WHERE id = %s", (val, str(A_CLIENT)))
            assert ei.value.pgcode == "42501" and "immutable" in str(ei.value), (col, ei.value)
        finally: c.rollback(); c.close()


def test_record_event_names_the_missing_actor(env):
    c = env.conn("mda_service")
    try:
        with pytest.raises(psycopg2.Error) as ei:
            with S.transaction(c, "mda_service", S.Identity(None, TA), switch_role=False) as cur:
                cur.execute("SELECT mda.record_event('x.y', 'clients', NULL, '{}'::jsonb)")
        assert ei.value.pgcode == "42501" and "no actor" in str(ei.value), ei.value
    finally: c.close()


def test_composite_foreign_keys_reject_cross_tenant_references_on_every_child_table(env):
    """The row-level policy checks the new row's own tenant; only the composite (tenant_id, id) foreign keys stop a row of tenant A from pointing at tenant B."""
    admin = seed.user_id(A, "admin"); oid, oid2 = uuid.uuid4(), uuid.uuid4()
    job = "INSERT INTO mda.jobs (tenant_id, client_id, title, period_start, period_end) VALUES (%s, %s, 'x', '2025-01-01', '2025-12-31')"
    obj = ("INSERT INTO mda.storage_objects (id, tenant_id, job_id, object_key, filename, content_type, size_bytes, sha256) VALUES (%s, %s, %s, %s, 'e.txt', 'text/plain', 1, %s)")
    for label, statement, own, cross, who in (("jobs -> clients", job, (str(TA), str(A_CLIENT)), (str(TA), str(B_CLIENT)), admin),
                                              ("storage_objects -> jobs", obj, (str(oid), str(TA), str(A_JOB), f"{TA}/{oid}", "0" * 64), (str(oid2), str(TA), str(seed.job_id(B, "FB01", 1)), f"{TA}/{oid2}", "0" * 64), admin)):
        ok = db(env, statement, own, actor=who, tenant=TA, iat=NOW(), mfa=True)
        assert ok[0] == "rows" or ok == ("rowcount", 1), (label, "the legitimate reference must work, or this test proves nothing", ok)
        res = db(env, statement, cross, actor=who, tenant=TA)
        assert res == ("error", "23503"), (label, res)


def test_the_table_owner_cannot_read_data_even_though_it_owns_the_tables(env):
    c = env.admin()
    try:
        c.autocommit = True
        with c.cursor() as cur:
            cur.execute("SET ROLE mda_owner")
            for t in ("clients", "jobs", "storage_objects", "memberships", "audit_events", "tenants"):
                cur.execute(f"SELECT count(*) FROM mda.{t}"); assert cur.fetchone()[0] == 0, f"FORCE RLS: the owner must see no rows of {t}"
            with pytest.raises(psycopg2.Error) as ei: cur.execute("INSERT INTO mda.clients (tenant_id, name) VALUES (gen_random_uuid(), 'x')")
            assert ei.value.pgcode in ("42501", "23503") or "row-level" in str(ei.value)
            cur.execute("SELECT set_config('app.actor_id', %s, false)", (str(S.SYSTEM_PRINCIPAL),))
            with pytest.raises(psycopg2.Error) as ei: cur.execute("INSERT INTO mda.users (id, kind, display_name) VALUES (gen_random_uuid(), 'service', 'rogue')")
            assert "row-level security" in str(ei.value), "the owner's only write path is the single bootstrap row"
    finally: c.close()


# ================================================================================================ deployment separation (demo vs real data)
def _tenant_insert(env, synthetic, actor=S.SYSTEM_PRINCIPAL):
    tid = uuid.uuid4()
    return db(env, "INSERT INTO mda.tenants (id, name, slug, is_synthetic) VALUES (%s, 'T', %s, %s)", (str(tid), f"t-{tid.hex[:10]}", synthetic), actor=actor, tenant=tid, as_service=True)


def test_demo_deployment_accepts_only_synthetic_tenants(env):
    assert _tenant_insert(env, True) == ("rowcount", 1)
    res = _tenant_insert(env, False)
    assert res == ("error", "42501"), res


def test_production_deployment_accepts_only_real_tenants_and_the_seed_refuses_it(cluster, workdir):
    p = M.build_database(cluster, "proddb", workdir / "prod_store", environment="production", do_seed=False)
    assert _tenant_insert(p, True) == ("error", "42501")
    assert _tenant_insert(p, False) == ("rowcount", 1)
    svc = p.conn("mda_service")
    try:
        with pytest.raises(RuntimeError, match="refusing to seed"): seed.seed(svc, LocalObjectStore(workdir / "prod_store"), "production")
    finally: svc.close()
    assert q(p, "SELECT count(*) FROM mda.tenants WHERE is_synthetic") == [(0,)]


def test_undeclared_environment_refuses_to_create_tenants(cluster, workdir):
    u = M.build_database(cluster, "undeclared", workdir / "undeclared", environment="demo", do_seed=False)
    c = u.admin(); c.autocommit = True
    # a database whose environment row was never declared: build one from scratch without declaring
    cluster.create_database("nodecl")
    from mdb import migrate, roles
    a = cluster.connect("nodecl"); roles.provision(a, "nodecl", cluster.passwords); migrate.Migrator(a).up(); a.close()
    e = M.Env(cluster, "nodecl", workdir / "nodecl")
    assert _tenant_insert(e, True) == ("error", "42501")


def test_deployment_environment_is_immutable_even_for_the_owner_and_a_superuser(env):
    c = env.admin(); c.autocommit = True
    with c.cursor() as cur:
        for who in ("postgres", "mda_owner"):
            cur.execute("RESET ROLE") if who == "postgres" else cur.execute("SET ROLE mda_owner")
            for stmt in ("UPDATE mda.deployment SET environment = 'production'", "DELETE FROM mda.deployment", "TRUNCATE mda.deployment"):
                try: cur.execute(stmt); rc = cur.rowcount
                except psycopg2.Error as e: rc = f"error {e.pgcode}"
                assert rc in (0, "error 42501"), (who, stmt, rc)
            try:
                cur.execute("INSERT INTO mda.deployment (environment) VALUES ('production')"); inserted = True
            except psycopg2.Error: inserted = False
            assert not inserted, "a second environment row must be impossible (singleton)"
    assert q(env, "SELECT environment FROM mda.deployment") == [("demo",)]


def test_synthetic_flag_and_slug_cannot_change_after_creation(env):
    for col, val in (("is_synthetic", "false"), ("slug", "'renamed'")):
        res = db(env, f"UPDATE mda.tenants SET {col} = {val} WHERE id = %s", (str(TA),), actor=S.SYSTEM_PRINCIPAL, tenant=TA, as_service=True)
        assert res == ("error", "42501"), (col, res)


# ================================================================================================ actor recorded for every write
def test_forged_actor_columns_are_overridden_by_the_session_actor(env):
    a, other = seed.user_id(A, "reviewer"), seed.user_id(A, "admin")
    res = db(env, "INSERT INTO mda.clients (tenant_id, name, created_by, updated_by, created_at) VALUES (%s, 'Forgery', %s, %s, '1999-01-01') RETURNING created_by, updated_by, created_at", (str(TA), str(other), str(other)), actor=a, tenant=TA)
    assert res[0] == "rows"
    cb, ub, ca = res[1][0]
    assert str(cb) == str(a) == str(ub), "created_by/updated_by must come from the session actor, not the payload"
    assert ca.year >= 2025, "created_at must be the server clock"


def test_write_without_actor_fails_for_every_role_and_table(env):
    tables = [("clients", "INSERT INTO mda.clients (tenant_id, name) VALUES (%s, 'x')", (str(TA),)),
              ("jobs", "INSERT INTO mda.jobs (tenant_id, client_id, title, period_start, period_end) VALUES (%s, %s, 'x', '2025-01-01', '2025-02-01')", (str(TA), str(A_CLIENT))),
              ("memberships", "INSERT INTO mda.memberships (tenant_id, user_id, role) VALUES (%s, %s, 'reviewer')", (str(TA), str(uuid.uuid4()))),
              ("users", "INSERT INTO mda.users (id, kind, email, display_name) VALUES (gen_random_uuid(), 'staff', 'n@example.test', 'n')", ())]
    for name, qy, p in tables:
        res = db(env, qy, p, actor=None, tenant=TA, as_service=True)
        assert res[0] == "error" and res[1] == "42501", (name, "service without actor", res)
    # the stamp trigger itself (reached only by roles with policy access): run as the owner with policies bypassed by a superuser
    c = env.admin(); c.autocommit = True
    with c.cursor() as cur:
        with pytest.raises(psycopg2.Error) as ei: cur.execute("INSERT INTO mda.clients (tenant_id, name) VALUES (%s, 'x')", (str(TA),))
    assert ei.value.pgcode == "42501" and "no actor" in str(ei.value), "even a superuser write is rejected when no actor is named"
    c.close()


def test_every_api_write_records_the_authenticated_actor_in_the_row_and_the_audit_log(env):
    api = env.client(); rev, adm = seed.user_id(A, "reviewer"), seed.user_id(A, "admin")
    h = M.bearer(rev)
    cid = api.post(f"/v1/tenants/{TA}/clients", headers=h, json={"name": "Audited Client"}).json()["id"]
    assert api.patch(f"/v1/tenants/{TA}/clients/{cid}", headers=h, json={"name": "Audited Client 2"}).status_code == 200
    jid = api.post(f"/v1/tenants/{TA}/jobs", headers=h, json={"client_id": cid, "title": "Audited job", "period_start": "2025-04-06", "period_end": "2026-04-05"}).json()["id"]
    assert api.patch(f"/v1/tenants/{TA}/jobs/{jid}", headers=h, json={"status": "open"}).status_code == 200
    oid = api.put(f"/v1/tenants/{TA}/jobs/{jid}/objects?filename=r.txt", headers=h, content=b"hello").json()["id"]
    assert api.get(f"/v1/tenants/{TA}/objects/{oid}", headers=h).status_code == 200
    mid = [m for m in api.get(f"/v1/tenants/{TA}/members", headers=M.bearer(adm)).json()["items"] if m["display_name"].startswith("Readonly")][0]["membership_id"]
    assert api.post(f"/v1/tenants/{TA}/members/{mid}/revoke", headers=M.bearer(adm)).status_code == 200
    for table, rid in (("clients", cid), ("jobs", jid), ("storage_objects", oid)):
        cb, ub = q(env, f"SELECT created_by, updated_by FROM mda.{table} WHERE id = %s", rid)[0]
        assert str(cb) == str(rev), (table, cb)
        if table != "storage_objects": assert str(ub) == str(rev)
    assert str(q(env, "SELECT revoked_by FROM mda.memberships WHERE id = %s", mid)[0][0]) == str(adm)
    events = q(env, "SELECT action, entity_type, actor_id, tenant_id, detail FROM mda.audit_events WHERE actor_id IN (%s, %s) AND occurred_at > now() - interval '5 minutes' ORDER BY id", str(rev), str(adm))
    actions = [(e[0], str(e[2])) for e in events]
    for needed in (("clients.insert", str(rev)), ("clients.update", str(rev)), ("jobs.insert", str(rev)), ("jobs.update", str(rev)), ("storage_objects.insert", str(rev)), ("object.download", str(rev)), ("memberships.update", str(adm))):
        assert needed in actions, f"missing audit event {needed}"
    assert all(str(e[3]) == str(TA) for e in events), "every event carries the tenant"
    upd = [e for e in events if e[0] == "clients.update"][0][4]
    assert upd == {"changed_columns": ["name"]}, "updates record which columns changed, never their values"
    assert "Audited" not in str([e[4] for e in events]), "audit detail must not copy client data"


def test_audit_events_cannot_be_forged_for_another_actor_or_tenant(env):
    rev = seed.user_id(A, "reviewer")
    # record_event attributes the event to the SESSION actor in the SESSION tenant: there is no parameter to choose either
    res = db(env, "SELECT mda.record_event('note.created', 'clients', NULL, '{}'::jsonb)", actor=rev, tenant=TA)
    assert res[0] == "rows"
    ev = q(env, "SELECT actor_id, tenant_id FROM mda.audit_events WHERE id = %s", res[1][0][0])[0]
    assert (str(ev[0]), str(ev[1])) == (str(rev), str(TA))
    # an outsider (member of A only) with a forged context for B cannot record anything in B
    res = db(env, "SELECT mda.record_event('note.created', 'clients', NULL, '{}'::jsonb)", actor=rev, tenant=TB)
    assert res == ("error", "42501"), res
    res = db(env, "SELECT mda.record_event('Bad Action', 'clients', NULL, '{}'::jsonb)", actor=rev, tenant=TA)
    assert res[0] == "error", "malformed action names are rejected"
    res = db(env, "SELECT mda.record_event('x.y', 'clients', NULL, %s::jsonb)", ('{"k":"' + "z" * 5000 + '"}',), actor=rev, tenant=TA)
    assert res[0] == "error", "oversized detail is rejected"
    res = db(env, "SELECT mda.record_event('x.y', 'clients', NULL, '{}'::jsonb)", actor=None, tenant=TA)
    assert res == ("error", "42501")


# ================================================================================================ revocation, disablement and MFA enforced by the database itself
def test_database_denies_a_revoked_membership_immediately(env):
    a = seed.user_id(A, "reviewer")
    assert db(env, "SELECT count(*) FROM mda.clients", actor=a, tenant=TA)[1][0][0] == 3
    c = env.admin(); c.autocommit = True
    with c.cursor() as cur: cur.execute("SELECT set_config('app.actor_id', %s, false)", (str(seed.user_id(A, "admin")),)); cur.execute("UPDATE mda.memberships SET revoked_at = now() WHERE user_id = %s AND tenant_id = %s", (str(a), str(TA)))
    c.close()
    res = db(env, "SELECT count(*) FROM mda.clients", actor=a, tenant=TA)
    assert res[1][0][0] == 0, "the very next statement after revocation must see nothing"
    assert db(env, "INSERT INTO mda.clients (tenant_id, name) VALUES (%s, 'x')", (str(TA),), actor=a, tenant=TA) == ("error", "42501")


def test_database_denies_disabled_users_and_old_sessions(env):
    a = seed.user_id(A, "reviewer"); issued = NOW() - dt.timedelta(minutes=10)
    assert db(env, "SELECT count(*) FROM mda.clients", actor=a, tenant=TA, iat=issued)[1][0][0] == 3
    # raise the revocation watermark: sessions issued before it are dead, newer sessions are fine
    sysp = S.SYSTEM_PRINCIPAL
    assert db(env, "UPDATE mda.users SET tokens_valid_after = now() WHERE id = %s", (str(a),), actor=sysp, as_service=True) == ("rowcount", 1)
    assert db(env, "SELECT count(*) FROM mda.clients", actor=a, tenant=TA, iat=issued)[1][0][0] == 0
    assert db(env, "SELECT count(*) FROM mda.clients", actor=a, tenant=TA, iat=NOW() + dt.timedelta(seconds=1))[1][0][0] == 3
    assert db(env, "UPDATE mda.users SET disabled_at = now() WHERE id = %s", (str(a),), actor=sysp, as_service=True) == ("rowcount", 1)
    assert db(env, "SELECT count(*) FROM mda.clients", actor=a, tenant=TA, iat=NOW() + dt.timedelta(seconds=1))[1][0][0] == 0


def test_database_requires_mfa_for_admin_but_not_for_other_roles(env):
    adm, rev = seed.user_id(A, "admin"), seed.user_id(A, "reviewer")
    assert db(env, "SELECT count(*) FROM mda.audit_events", actor=adm, tenant=TA, mfa=True)[1][0][0] > 0
    assert db(env, "SELECT count(*) FROM mda.audit_events", actor=adm, tenant=TA, mfa=False)[1][0][0] == 0, "admin without MFA sees nothing privileged"
    assert db(env, "SELECT count(*) FROM mda.clients", actor=adm, tenant=TA, mfa=False)[1][0][0] == 0
    assert db(env, "INSERT INTO mda.clients (tenant_id, name) VALUES (%s, 'x')", (str(TA),), actor=adm, tenant=TA, mfa=False) == ("error", "42501")
    assert db(env, "SELECT count(*) FROM mda.clients", actor=rev, tenant=TA, mfa=False)[1][0][0] == 3


def test_a_session_with_no_issue_time_is_treated_as_revoked(env):
    a = seed.user_id(A, "reviewer")
    c = env.conn("mda_authenticator")
    try:
        with c.cursor() as cur:
            cur.execute("SET LOCAL ROLE mda_authenticated")
            cur.execute("SELECT set_config('app.actor_id', %s, true), set_config('app.tenant_id', %s, true)", (str(a), str(TA)))
            cur.execute("SELECT count(*) FROM mda.clients"); assert cur.fetchone()[0] == 0, "no app.token_iat => fail closed"
    finally: c.close()


def test_membership_history_is_final_and_cannot_be_deleted(env):
    sysp, a = S.SYSTEM_PRINCIPAL, seed.user_id(A, "revoked")
    res = db(env, "UPDATE mda.memberships SET revoked_at = NULL WHERE user_id = %s AND tenant_id = %s", (str(a), str(TA)), actor=sysp, tenant=TA, as_service=True)
    assert res == ("error", "42501"), "a revoked membership cannot be un-revoked"
    assert db(env, "DELETE FROM mda.memberships WHERE tenant_id = %s", (str(TA),), actor=sysp, tenant=TA, as_service=True)[0] == "error"
    res = db(env, "INSERT INTO mda.memberships (tenant_id, user_id, role) VALUES (%s, %s, 'reviewer')", (str(TA), str(a)), actor=sysp, tenant=TA, as_service=True)
    assert res == ("rowcount", 1), "re-admission is a new membership row"


# ================================================================================================ honest limits (documented, see RISK_REGISTER R26)
def test_known_limit_identity_is_taken_from_transaction_settings_set_by_the_api(env):
    """KNOWN LIMIT, asserted so it cannot be forgotten: the database trusts `app.actor_id` set by the API process.
    Anyone who can run arbitrary SQL as mda_authenticated (e.g. via SQL injection in the API) can claim another user's identity.
    Mitigations in place: the API uses bind parameters only (tests/test_static_guards.py), the login has no privileges of its own, and
    a forged identity still needs an ACTIVE membership, MFA for admin, and a session timestamp. Not mitigated: impersonation of a user who has those."""
    victim = seed.user_id(A, "reviewer")
    res = db(env, "SELECT count(*) FROM mda.clients", actor=victim, tenant=TA)
    assert res[1][0][0] == 3
