"""Token verification, MFA, session expiry/revocation and configuration. Part of: make test-isolation"""
import base64, datetime as dt, json, uuid
import httpx, jwt, pytest
import mda_support as M
from api.auth import AuthError, HttpJwks, StaticJwks, TokenVerifier, MAX_LIFETIME_SECONDS
from api.config import ConfigError, Settings
from mdb import seed, session as S
from test_isolation import TA, TB, A_CLIENT

UTC = dt.timezone.utc
SUB = seed.user_id("alder", "reviewer")
verifier = lambda: TokenVerifier(StaticJwks(M.KEYS.jwks()), M.ISS, M.AUD)


def reason(token):
    with pytest.raises(AuthError) as ei: verifier().verify(token)
    return ei.value.reason


# ------------------------------------------------------------------------------------------------ verifier
def test_valid_tokens_verify_for_both_algorithms():
    for alg, kid in (("RS256", "rsa1"), ("ES256", "ec1")):
        p = verifier().verify(M.KEYS.mint(SUB, alg=alg, kid=kid))
        assert p.user_id == SUB and p.mfa is True and p.expires_at > p.issued_at


def test_mfa_is_recognised_only_from_the_amr_claim():
    assert verifier().verify(M.KEYS.mint(SUB, mfa=False)).mfa is False
    assert verifier().verify(M.KEYS.mint(SUB, extra={"amr": "mfa"})).mfa is False            # a string is not a list
    assert verifier().verify(M.KEYS.mint(SUB, extra={"amr": ["otp"]})).mfa is False          # only the literal 'mfa' counts
    assert verifier().verify(M.KEYS.mint(SUB, extra={"mfa": True}, mfa=False)).mfa is False   # a custom claim is not amr


@pytest.mark.parametrize("kw,expect", [
    (dict(iss="https://evil.example/"), "bad_issuer"), (dict(aud="someone-else"), "bad_audience"),
    (dict(iat=dt.datetime.now(UTC) - dt.timedelta(hours=2), ttl=60), "expired"),
    (dict(ttl=MAX_LIFETIME_SECONDS + 60), "lifetime_not_allowed"), (dict(ttl=-5), "lifetime_not_allowed"),
    (dict(drop=("exp",)), "invalid:MissingRequiredClaimError"), (dict(drop=("iat",)), "invalid:MissingRequiredClaimError"),
    (dict(drop=("aud",)), "invalid:MissingRequiredClaimError"), (dict(drop=("iss",)), "invalid:MissingRequiredClaimError"), (dict(drop=("sub",)), "invalid:MissingRequiredClaimError"),
    (dict(iat=dt.datetime.now(UTC) + dt.timedelta(hours=1)), "invalid:ImmatureSignatureError"),
    (dict(kid="nope"), "unknown_kid"), (dict(key=M.KEYS.other), "invalid:InvalidSignatureError"),
])
def test_bad_tokens_are_rejected(kw, expect):
    assert reason(M.KEYS.mint(SUB, **kw)) == expect


def test_sub_must_be_a_canonical_uuid():
    assert reason(M.KEYS.mint("not-a-uuid")) == "sub_not_uuid"
    assert reason(M.KEYS.mint(str(SUB).upper())) == "sub_not_canonical_uuid"
    assert reason(M.KEYS.mint(str(SUB).replace("-", ""))) == "sub_not_canonical_uuid"


def test_algorithm_confusion_and_none_are_refused():
    now = int(dt.datetime.now(UTC).timestamp())
    claims = {"iss": M.ISS, "aud": M.AUD, "sub": str(SUB), "iat": now - 1, "exp": now + 600}
    pub_pem = M.KEYS.rsa.public_key().public_bytes(__import__("cryptography").hazmat.primitives.serialization.Encoding.PEM, __import__("cryptography").hazmat.primitives.serialization.PublicFormat.SubjectPublicKeyInfo)
    # HS256 signed with the RSA public key as the shared secret (classic confusion attack)
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    h = b64(json.dumps({"alg": "HS256", "kid": "rsa1", "typ": "JWT"}).encode()); p = b64(json.dumps(claims).encode())
    import hashlib, hmac
    sig = b64(hmac.new(pub_pem, f"{h}.{p}".encode(), hashlib.sha256).digest())
    assert reason(f"{h}.{p}.{sig}") == "alg_not_allowed"
    none = f"{b64(json.dumps({'alg': 'none', 'kid': 'rsa1'}).encode())}.{p}."
    assert reason(none) == "alg_not_allowed"
    assert reason(M.KEYS.mint(SUB, alg="ES256", kid="rsa1")) == "key_type_mismatch"        # kid points at an RSA key but the token claims ES256
    assert reason(M.KEYS.mint(SUB, alg="RS256", kid="ec1")) == "key_type_mismatch"


def test_tampered_payload_and_garbage_are_rejected():
    t = M.KEYS.mint(SUB)
    h, p, s = t.split(".")
    forged = json.loads(base64.urlsafe_b64decode(p + "=="))
    forged["sub"] = str(seed.user_id("brindle", "admin"))
    p2 = base64.urlsafe_b64encode(json.dumps(forged).encode()).rstrip(b"=").decode()
    assert reason(f"{h}.{p2}.{s}") == "invalid:InvalidSignatureError"
    for junk in ("", "x", "a.b", "a.b.c", "Bearer " + t, t + "x" * 9000, None, 123, b"bytes"):
        with pytest.raises(AuthError): verifier().verify(junk)


def test_jwks_with_private_material_or_no_keys_is_refused():
    jwks = M.KEYS.jwks()
    with pytest.raises(AuthError, match="private_key"): StaticJwks({"keys": [{**jwks["keys"][0], "d": "AAAA"}]})
    with pytest.raises(AuthError, match="jwks_empty"): StaticJwks({"keys": []})
    with pytest.raises(AuthError, match="kid"): StaticJwks({"keys": [{k: v for k, v in jwks["keys"][0].items() if k != "kid"}]})
    with pytest.raises(AuthError): TokenVerifier(StaticJwks(jwks), "", M.AUD)


# ------------------------------------------------------------------------------------------------ remote JWKS
def _http(handler, clock):
    return HttpJwks("https://idp.example.test/jwks", httpx.Client(transport=httpx.MockTransport(handler)), ttl=300, min_refresh=30, clock=clock)


def test_http_jwks_caches_rotates_and_fails_closed():
    t = [0.0]; calls = []; state = {"jwks": M.KEYS.jwks(), "fail": False}
    def handler(req):
        calls.append(1)
        if state["fail"]: return httpx.Response(500)
        return httpx.Response(200, json=state["jwks"])
    j = _http(handler, lambda: t[0]); v = TokenVerifier(j, M.ISS, M.AUD)
    assert v.verify(M.KEYS.mint(SUB)).user_id == SUB and len(calls) == 1
    v.verify(M.KEYS.mint(SUB)); assert len(calls) == 1, "cached"
    # an unknown kid triggers at most one refetch per min_refresh window
    for _ in range(3):
        with pytest.raises(AuthError, match="unknown_kid"): v.verify(M.KEYS.mint(SUB, kid="rotated"))
    assert len(calls) == 1, "refetch is rate limited inside the window"
    t[0] = 100.0
    with pytest.raises(AuthError, match="unknown_kid"): v.verify(M.KEYS.mint(SUB, kid="rotated"))
    assert len(calls) == 2
    # key rotation: the new key appears at the provider
    new = M.Keys(); state["jwks"] = {"keys": [{**new.jwks()["keys"][0], "kid": "rotated"}]}; t[0] = 200.0
    assert v.verify(new.mint(SUB, kid="rotated")).user_id == SUB
    # provider outage after the cache expires: fail closed, never accept stale-or-unknown
    state["fail"] = True; t[0] = 1000.0
    with pytest.raises(AuthError, match="jwks_fetch_failed"): v.verify(new.mint(SUB, kid="rotated"))


def test_http_jwks_must_be_https():
    with pytest.raises(AuthError, match="https"): HttpJwks("http://idp.example.test/jwks", httpx.Client())


def test_jwks_outage_is_a_503_not_an_open_door(env):
    j = _http(lambda req: httpx.Response(503), lambda: 0.0)
    from api.db import Database
    from mdb.store import LocalObjectStore
    from fastapi.testclient import TestClient
    db = Database(env.settings()); env._dbs.append(db)
    app = M.create_app(env.settings(), TokenVerifier(j, M.ISS, M.AUD), db, LocalObjectStore(env.store_dir))
    r = TestClient(app, raise_server_exceptions=False).get("/v1/me", headers=M.bearer(SUB))
    assert r.status_code == 503 and r.json() == {"error": "unavailable"}


# ------------------------------------------------------------------------------------------------ API behaviour
def test_unauthenticated_and_invalid_tokens_get_a_uniform_401(env):
    api = env.client()
    bodies = set()
    for h in ({}, {"Authorization": "Bearer junk"}, M.bearer(SUB, iss="https://evil.example/"), M.bearer(SUB, aud="x"), M.bearer(SUB, ttl=-10), M.bearer(SUB, kid="nope")):
        r = api.get("/v1/me", headers=h)
        assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
        bodies.add(r.text)
    assert bodies == {'{"error":"unauthorized"}'}, "the response must not reveal WHY a token failed"


def test_admin_without_mfa_is_refused_everywhere_and_other_roles_are_not(env):
    api = env.client(); adm = seed.user_id("alder", "admin")
    no_mfa = M.bearer(adm, mfa=False)
    for url in (f"/v1/tenants/{TA}/clients", f"/v1/tenants/{TA}/members", f"/v1/tenants/{TA}/audit"):
        r = api.get(url, headers=no_mfa)
        assert r.status_code == 403 and r.json() == {"error": "mfa_required"}, url
    assert api.get(f"/v1/tenants/{TA}/members", headers=M.bearer(adm, mfa=True)).status_code == 200
    assert api.get(f"/v1/tenants/{TA}/clients", headers=M.bearer(seed.user_id("alder", "reviewer"), mfa=False)).status_code == 200
    me = api.get("/v1/me", headers=no_mfa).json()
    assert me["mfa"] is False and me["memberships"][0]["mfa_required"] is True


def test_revocation_takes_effect_on_the_next_request_with_the_same_valid_token(env):
    api = env.client(); adm, ro = M.bearer(seed.user_id("alder", "admin")), M.bearer(seed.user_id("alder", "readonly"))
    assert api.get(f"/v1/tenants/{TA}/clients", headers=ro).status_code == 200
    members = api.get(f"/v1/tenants/{TA}/members", headers=adm).json()["items"]
    mid = next(m["membership_id"] for m in members if m["display_name"].startswith("Readonly"))
    assert api.post(f"/v1/tenants/{TA}/members/{mid}/revoke", headers=adm).status_code == 200
    assert api.get(f"/v1/tenants/{TA}/clients", headers=ro).status_code == 404, "the token is still valid but the membership is not"
    assert api.post(f"/v1/tenants/{TA}/members/{mid}/revoke", headers=adm).status_code == 404, "revoking twice is not a success"


def test_session_revocation_watermark_and_disabled_user_return_401(env):
    api = env.client(); sub = seed.user_id("alder", "reviewer")
    old = M.bearer(sub, iat=dt.datetime.now(UTC) - dt.timedelta(minutes=30))
    assert api.get("/v1/me", headers=old).status_code == 200
    svc = env.conn("mda_service")
    try:
        with S.transaction(svc, "mda_service", S.Identity(S.SYSTEM_PRINCIPAL), switch_role=False) as cur:
            cur.execute("UPDATE mda.users SET tokens_valid_after = now() WHERE id = %s", (str(sub),))
        assert api.get("/v1/me", headers=old).status_code == 401, "sessions issued before the watermark are dead"
        assert api.get("/v1/me", headers=M.bearer(sub, iat=dt.datetime.now(UTC) + dt.timedelta(seconds=2))).status_code == 200, "a new login works"
        with S.transaction(svc, "mda_service", S.Identity(S.SYSTEM_PRINCIPAL), switch_role=False) as cur:
            cur.execute("UPDATE mda.users SET disabled_at = now() WHERE id = %s", (str(sub),))
        assert api.get("/v1/me", headers=M.bearer(sub, iat=dt.datetime.now(UTC) + dt.timedelta(seconds=2))).status_code == 401
    finally: svc.close()


def test_unknown_user_with_a_valid_token_is_unauthorized(env):
    r = env.client().get("/v1/me", headers=M.bearer(uuid.uuid4()))
    assert r.status_code == 401


def test_token_cannot_choose_the_tenant(env):
    """Tenant comes only from the URL and is checked against membership; claims, headers and query strings cannot widen access."""
    api = env.client(); h = M.bearer(seed.user_id("alder", "reviewer"), extra={"tenant_id": str(TB), "tid": str(TB), "role": "admin"})
    h["X-Tenant-Id"] = str(TB)
    assert api.get(f"/v1/tenants/{TB}/clients?tenant_id={TB}", headers=h).status_code == 404
    assert api.get(f"/v1/tenants/{TA}/members", headers=h).status_code == 403, "a 'role': 'admin' claim grants nothing"


# ------------------------------------------------------------------------------------------------ configuration
GOOD = {"MDA_DB_HOST": "db.internal", "MDA_DB_NAME": "mda", "MDA_DB_PASSWORD": "p" * 30, "MDA_JWT_ISSUER": M.ISS, "MDA_JWT_AUDIENCE": M.AUD, "MDA_JWKS_URL": "https://idp.example.test/jwks", "MDA_STORE_DIR": "/var/lib/mda"}


def test_settings_validate_and_never_print_secrets():
    s = Settings.from_env(GOOD)
    assert s.db_user == "mda_authenticator" and s.db_sslmode == "verify-full"
    assert GOOD["MDA_DB_PASSWORD"] not in repr(s) and GOOD["MDA_DB_PASSWORD"] not in str(s)


@pytest.mark.parametrize("change,msg", [
    ({"MDA_DB_PASSWORD": "short"}, "shorter than 24"), ({"MDA_DB_PASSWORD": ""}, "MDA_DB_PASSWORD is not set"), ({"MDA_DB_HOST": ""}, "MDA_DB_HOST"),
    ({"MDA_DB_SSLMODE": "disable"}, "verify-full"), ({"MDA_DB_SSLMODE": "require"}, "verify-full"), ({"MDA_DB_USER": "postgres"}, "mda_authenticator"),
    ({"MDA_JWKS_URL": "http://idp/jwks"}, "https"), ({"MDA_JWKS_FILE": "/k.json"}, "exactly one"), ({"MDA_JWKS_URL": ""}, "exactly one"),
    ({"MDA_JWT_ISSUER": ""}, "MDA_JWT_ISSUER"), ({"MDA_JWT_AUDIENCE": ""}, "MDA_JWT_AUDIENCE"), ({"MDA_STORE_DIR": ""}, "MDA_STORE_DIR"),
])
def test_bad_settings_fail_at_startup_with_the_variable_name(change, msg):
    with pytest.raises(ConfigError, match=msg): Settings.from_env({**GOOD, **change})
    for v in change.values():
        pass
