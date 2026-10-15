"""Build the hands-on sample demo's dataset (docsdue/sample-only-hands-on): every case scripts/sample_cases.py can build from the manifest, put
into a throwaway PostgreSQL 16 exactly as its fixture says, then the real API's GET answers recorded into src/public/demo_snapshot/ (as
scripts/build_demo_snapshot.py does for the dense demo). The public app serves those answers read-only: no database, no model, no cost.

  python scripts/build_sample_demo.py        (or: make sample-demo)

How a case goes in:
  - its client and job, the checklist template and the job's facts through the API, as a person would set them up;
  - its documents as database rows that say exactly what the fixture says: the upload's state and file name, the reading's state and document
    type, each field's status, date, alternatives and text. They are written directly (as the operator, with the intake triggers off for these
    inserts only, in this throwaway database), because a fixture states a reading's outcome, not the file that produced it;
  - its evidence links and decisions through the API, in the fixture's order and with the fixture's reasons, so the API's own rules apply.
The checklist on every screen is then the real engine's answer (src/requirements), worked out by the real API from those rows. The build
checks each recorded checklist against the engine's own result for the fixture (scripts/sample_cases.py Case.expected) and stops on any
difference. The recording is scanned for tokens and keys before it is written. Nothing here is real: every client, document and reason is
the fixtures' synthetic data."""
import datetime as dt, hashlib, json, pathlib, re, shutil, sys, tempfile, uuid
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(ROOT / "scripts")]
OUT = ROOT / "src" / "public" / "demo_snapshot"
NS = uuid.UUID("6f1c3a52-5d0e-4c3e-9a7e-2b8d6c0f4e11")                       # deterministic ids: the same case gets the same ids on every build
SCANNER = "FakeAV 1/1"                                                       # the test scanner the local demo uses (tests/mda_support.py)
UPLOAD_TYPE = "application/pdf"


def sid(*parts) -> str: return str(uuid.uuid5(NS, "/".join(parts)))


def period_name(start: dt.date, end: dt.date) -> str:
    m = lambda d: d.strftime("%b")
    return f"VAT {m(start)}–{m(end)} {end.year}" if start.year == end.year else f"VAT {m(start)} {start.year}–{m(end)} {end.year}"


class Builder:
    def __init__(self, env, T, admin, reviewer):
        import mda_support as M
        self.env, self.T, self.api = env, T, env.client()
        self.H = {"admin": M.bearer(admin), "reviewer": M.bearer(reviewer)}
        self.reviewer = reviewer
        self.vat = next(t["id"] for t in self.ok(self.api.get(f"/v1/tenants/{T}/requirement-templates", headers=self.H["reviewer"]), 200)["items"]
                        if t["builtin"] and t["key"] == "vat_quarterly")

    def ok(self, r, code):
        if r.status_code != code: raise RuntimeError(f"{r.request.method} {r.request.url.path}: {r.status_code} {r.text[:300]}")
        return r.json()

    def call(self, method, path, body=None, who="reviewer", code=200):
        return self.ok(self.api.request(method, f"/v1/tenants/{self.T}{path}", headers=self.H[who], json=body), code)

    def version(self, jid): return self.call("GET", f"/jobs/{jid}/requirements")["checklist_version"]

    def seed(self, case, tag="base") -> dict:
        """One case as a fresh job. tag names the copy (each hands-on branch is a separate copy of the same case). Returns its ids."""
        cid = self.call("POST", "/clients", {"name": case.client}, code=201)["id"]
        jid = self.call("POST", "/jobs", {"client_id": cid, "title": f"{case.id} {case.row['scenario']} - {case.client}",
                                          "period_start": case.period.start.isoformat(), "period_end": case.period.end.isoformat(), "status": "open"}, code=201)["id"]
        self.call("PUT", f"/jobs/{jid}/checklist", {"template_id": self.vat})
        for k, v in case.facts.items():
            self.call("POST", f"/jobs/{jid}/requirements/facts", {"key": k, "value": v, "checklist_version": self.version(jid)})
        docs = {d.id: str(uuid.uuid4()) for d in case.docs}
        self.documents(case, jid, docs)
        refused = []
        steps = sorted([("link", l.seq, l) for l in case.links] + [("decision", d.seq, d) for d in case.decisions], key=lambda x: x[1])
        for kind, _, x in steps:
            if kind == "link":
                self.call("POST", f"/jobs/{jid}/requirements/links", {"item_key": x.item, "upload_id": docs[x.document], "action": x.action, "reason": x.reason,
                                                                       "checklist_version": self.version(jid)})
            else:
                r = self.api.post(f"/v1/tenants/{self.T}/jobs/{jid}/requirements/decisions", headers=self.H["reviewer"],
                                  json={"item_key": x.item, "action": x.action, "reason": x.reason, "checklist_version": self.version(jid)})
                if r.status_code == 422 and r.json().get("error") == "nothing_accepted":
                    # the fixture was written for both policies; with a person accepting (the default) the API refuses to confirm a set that has
                    # nothing accepted yet. That refusal is the product's behaviour, so it is recorded with the case, not worked around.
                    refused.append({"item": x.item, "action": x.action, "error": "nothing_accepted", "message": r.json().get("message")})
                else: self.ok(r, 200)
        if case.template.sha256 != case.decided_on.sha256:                  # the rule-update case: decisions made, then the checklist's rule changes
            t2 = self.call("POST", "/requirement-templates", {"content": case.template.content}, who="admin", code=201)["id"]
            k = self.call("GET", f"/jobs/{jid}/requirements")
            self.call("PUT", f"/jobs/{jid}/checklist", {"template_id": t2, "version": k["checklist"]["version"]})
        return {"client": cid, "job": jid, "docs": docs, "refused": refused}

    def documents(self, case, jid, ids):
        """The fixture's documents as the rows the engine reads (src/requirements/store.py gather), written as the operator."""
        if not case.docs: return
        from extraction import prompt
        a = self.env.admin()
        try:
            with a.cursor() as cur:
                cur.execute("SET session_replication_role = replica")          # this transaction only: the intake triggers would refuse a stated outcome
                cur.execute("SELECT id FROM mda.model_configs ORDER BY created_at LIMIT 1"); cfg = cur.fetchone()[0]
                now, who, T, cfg = dt.datetime.now(dt.timezone.utc), str(self.reviewer), str(self.T), str(cfg)
                for d in case.docs:
                    uid = ids[d.id]; sha = hashlib.sha256(f"{case.id}/{jid}/{d.id}".encode()).hexdigest()
                    obj = str(uuid.uuid4()) if d.upload_state == "clean" else None
                    if obj:
                        cur.execute("""INSERT INTO mda.storage_objects (id, tenant_id, job_id, object_key, filename, content_type, size_bytes, sha256, created_at, created_by, updated_at, updated_by)
                                       VALUES (%s,%s,%s,%s,%s,%s,0,%s,%s,%s,%s,%s)""", (obj, T, jid, f"{T}/{obj}", d.filename, UPLOAD_TYPE, sha, now, who, now, who))
                    clean = d.upload_state == "clean"
                    cur.execute("""INSERT INTO mda.uploads (id, tenant_id, job_id, filename, declared_content_type, size_bytes, sha256, quarantine_key, state, reason,
                                   detected_type, pages, scan_engine, duplicate_of, released_object_id, decided_at, created_at, created_by, updated_at, updated_by)
                                   VALUES (%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (uid, T, jid, d.filename, UPLOAD_TYPE, sha, f"{T}/{uid}", d.upload_state,
                                 __import__("sample_cases").REJECTED_REASON if d.upload_state == "rejected" else None,
                                 "pdf" if clean else None, 1 if clean else None, SCANNER if clean else None, d.duplicate_of, obj,
                                 None if d.upload_state == "quarantined" else now, now, who, now, who))
                    if not d.extraction_state: continue
                    done = d.extraction_state in ("extracted", "needs_review", "reviewed")
                    cur.execute("""INSERT INTO mda.extraction_results (tenant_id, upload_id, object_id, state, reason, doc_type, vat_number_present, config_id, prompt_version,
                                   prompt_sha256, schema_version, decided_at, created_at, created_by, updated_at, updated_by)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (T, uid, obj or str(uuid.uuid4()), d.extraction_state, case.failure_reason if d.extraction_state == "failed_recoverable" else None,
                                 d.doc_type if done else None, d.vat_number_present if done else None, cfg if done else None, prompt.PROMPT_VERSION if done else None,
                                 prompt.PROMPT_SHA256 if done else None, prompt.SCHEMA_VERSION if done else None, now if done else None, now, who, now, who))
                    for name, f in (d.fields or {}).items():
                        cur.execute("""INSERT INTO mda.extraction_fields (tenant_id, upload_id, name, status, value_date, value_text, evidence_verified, alternatives,
                                       created_at, created_by, updated_at, updated_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                                    (T, uid, name, f.status, f.date, f.text, f.status == "verified", [x.isoformat() for x in f.alternatives], now, who, now, who))
            a.commit()
        finally: a.close()


def check(case, got: dict) -> list[str]:
    """The recorded checklist must be the engine's own answer for the fixture: same items, states, reasons and candidates' problems."""
    exp = case.expected()
    key = lambda r: {i["key"]: (i["state"], sorted(i.get("reasons") or []), sorted(p for c in i.get("candidates") or [] for p in c.get("problems") or [])) for i in r["items"]}
    e, g = key(exp), key(got)
    return [f"{case.id} {k}: expected {e.get(k)}, recorded {g.get(k)}" for k in sorted(set(e) | set(g)) if e.get(k) != g.get(k)]


def main() -> int:
    import demo, sample_cases as SC
    import mda_support as M
    from mdb import seed, session as S
    from requirements import store
    from extraction import ops as xops
    from build_demo_snapshot import record, SECRET, VISITOR_ID
    work = pathlib.Path(tempfile.mkdtemp(prefix="mda-sample-"))
    c = env = None
    try:
        off = demo.no_netns()
        if off: work, _ = demo.resolve_workdir(work)
        c, note = demo.demo_cluster(off)
        env = M.build_database(c, "sample", work / "store", seed_jobs=False)
        svc = env.conn("mda_service")
        try:
            with S.transaction(svc, "mda_service", S.Identity(S.SYSTEM_PRINCIPAL), switch_role=False) as cur: store.publish_builtins(cur)
            xops.approve_config(svc, provider="gemini", model="gemini-3.5-flash-lite", key_env="GEMINI_API_KEY", supports_pdf=True, supports_images=True,
                                report_path=ROOT / "evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z/report.json",
                                approved_by="local demo, re-applying the reviewer's approval of the named run")
        finally: svc.close()
        T = seed.tenant_id("alder")
        b = Builder(env, T, seed.user_id("alder", "admin"), seed.user_id("alder", "reviewer"))
        cases = SC.cases()
        seeded = {x.id: b.seed(x) for x in cases}
        responses, files = record(b.api, T, b.H["reviewer"])
        practice = next(m["tenant_name"] for m in b.api.get("/v1/me", headers=b.H["reviewer"]).json()["memberships"] if m["tenant_id"] == str(T))
        problems = []
        for x in cases:
            problems += check(x, responses[f"/v1/tenants/{T}/jobs/{seeded[x.id]['job']}/requirements"]["json"])
        if problems: print("REFUSED: a recorded checklist differs from the engine's answer for its fixture:\n  " + "\n  ".join(problems), file=sys.stderr); return 2
        mine = {s["client"] for s in seeded.values()}
        cl = responses[f"/v1/tenants/{T}/clients"]["json"]
        cl["items"] = [x for x in cl["items"] if x["id"] in mine]           # the seed's three practice clients have no case: they are not in the sample
    finally:
        try:
            if env: env.close()
        finally:
            if c: c.destroy()
            shutil.rmtree(work, ignore_errors=True)
    me = {"user": {"id": VISITOR_ID, "kind": "staff", "email": None, "display_name": "Demo visitor"}, "mfa": False, "demo": True,
          "memberships": [{"tenant_id": str(T), "tenant_name": practice, "role": "read_only", "mfa_required": False}], "session_expires_at": None}
    summary = SC.summary()
    cases_index = [{"id": x.id, "job_id": seeded[x.id]["job"], "client": x.client, "group": x.group, "scenario": x.row["scenario"],
                    "expected_behavior": x.row["expected_behavior"], "source": x.source, "known_limit": x.known_limit,
                    "refused_by_api": seeded[x.id]["refused"]} for x in cases]
    index = {"format": 2, "kind": "sample_cases", "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "tenant_id": str(T), "jobs": len(cases),
             "note": "Synthetic sample cases, each built from one fixture named in docs/sample_demo/docsdue-fixture-test-manifest.csv and recorded from the real "
                     "API. Read-only; nothing here is real.",
             "cases": cases_index, "not_built": summary["not_built"], "me": me, "responses": responses}
    text = json.dumps(index, indent=None, sort_keys=True, separators=(",", ":"))
    hit = SECRET.search(text)
    if hit: print(f"REFUSED: something that looks like a token or key is in the recording (at offset {hit.start()})", file=sys.stderr); return 2
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / "previews").mkdir(parents=True)
    (OUT / "index.json").write_text(text + "\n")
    for name, data in files.items(): (OUT / name).write_bytes(data)
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(json.dumps({"ok": True, "cases": len(cases), "not_built": sorted(summary["not_built"]), "responses": len(responses), "bytes": size, "built_at": index["built_at"]}))
    return 0


if __name__ == "__main__": sys.exit(main())
