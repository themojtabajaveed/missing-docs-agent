"""Offer A eval, step 2: put documents through the product's real path, one at a time, and record what happened to each.

  GEMINI_API_KEY=<key, or any placeholder where a proxy injects it> \
  python evals/offer_a_end_to_end/run_pipeline.py --govuk-dir <dir from fetch_govuk.py> --out evals/offer_a_end_to_end/results/pipeline.json \
      [--hold <stop-file>]

The path is the one scripts/demo.py builds, with the real model instead of the loopback fake:
  staff upload API -> quarantine -> intake worker (sandboxed content validation, FakeScanner: real ClamAV is not installed here)
  -> extraction worker (approved gemini-3.5-flash-lite config, prompt v3, evidence checks against the document's own text)
  -> checklist engine (built-in vat_quarterly template) -> review queue -> chase draft (drafted only: never approved, handed off or sent).

Everything runs in a throwaway PostgreSQL 16 cluster that is destroyed at the end. The 126 dev_v1 documents are synthetic; the gov.uk files are
public guidance pages and are uploaded to a separate client named as a stress test. Synthetic documents are spread over the four VAT quarters
of the 2025-26 tax year in manifest order (document i goes to quarter i mod 4), so most documents in each job are outside its quarter: that is
how wrong-period handling is measured. The checklist is read twice: with the default policy (a person accepts every document) and with the
practice's automatic-acceptance policy turned on in this throwaway database only.

--hold: after the run, serve the review screen on 127.0.0.1:8766, write sign-in links next to --out, and wait until the stop file exists
(used to take the screenshots with shots.py)."""
import argparse, datetime as dt, json, os, pathlib, sys, tempfile, time, shutil

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(ROOT / "scripts")]
MANIFEST = ROOT / "data/eval/manifests/dev_v1.json"
M4_REPORT = ROOT / "evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z/report.json"
QUARTERS = [("2025-04-01", "2025-06-30", "Apr-Jun 2025"), ("2025-07-01", "2025-09-30", "Jul-Sep 2025"),
            ("2025-10-01", "2025-12-31", "Oct-Dec 2025"), ("2026-01-01", "2026-03-31", "Jan-Mar 2026")]
SYN_CLIENT = "Marlowe Dev Trading (SYNTHETIC)"
GOV_CLIENT = "GOV.UK public pages (stress test, not a client)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--govuk-dir", required=True); ap.add_argument("--out", required=True); ap.add_argument("--hold")
    ap.add_argument("--limit", type=int, help="first N synthetic documents only (smoke test)")
    a = ap.parse_args(argv)
    if not os.environ.get("GEMINI_API_KEY"): raise SystemExit("GEMINI_API_KEY must be set (a placeholder is enough where a proxy injects the key)")
    import mda_support as M
    from mdb import seed, session as S
    from extraction import ops as xops
    from requirements import store
    import demo

    man = json.loads(MANIFEST.read_text())
    docs = man["docs"][: a.limit] if a.limit else man["docs"]
    gov = json.loads((ROOT / "evals/offer_a_end_to_end/govuk_fetch.json").read_text())
    gdir = pathlib.Path(a.govuk_dir)
    gov_files = [("fetched", r["id"], gdir / r["file"]) for r in gov["results"] if r["fetched"]] + \
                [("derived", d["file"].removesuffix(".pdf"), gdir / d["file"]) for d in gov["derived_renderings"]]

    work = pathlib.Path(tempfile.mkdtemp(prefix="offer-a-"))
    c = env = srv = None
    try:
        c = M.new_cluster()
        env = M.build_database(c, "offera", work / "store", seed_jobs=False)
        svc = env.conn("mda_service")
        try:
            with S.transaction(svc, "mda_service", S.Identity(S.SYSTEM_PRINCIPAL), switch_role=False) as cur: store.publish_builtins(cur)
            cfg = xops.approve_config(svc, provider="gemini", model="gemini-3.5-flash-lite", key_env="GEMINI_API_KEY", supports_pdf=True, supports_images=True,
                                      report_path=M4_REPORT, approved_by="offer A eval, re-applying the reviewer's approval of the named run (throwaway database)")["config_id"]
        finally: svc.close()
        T = seed.tenant_id("alder")
        H = lambda who="reviewer", **k: M.bearer(seed.user_id("alder", who), **k)
        api = env.client()

        def ok(r, code):
            if r.status_code != code: raise RuntimeError(f"{r.request.method} {r.request.url.path}: {r.status_code} {r.text[:300]}")
            return r.json()

        ok(api.put(f"/v1/tenants/{T}/extraction-policy", headers=H("admin"), json={"config_ids": [cfg], "max_calls_per_document": 3,
                   "max_calls_per_job_day": 60, "max_calls_per_tenant_day": 300, "deadline_seconds": 90}), 200)
        vat = next(t["id"] for t in ok(api.get(f"/v1/tenants/{T}/requirement-templates", headers=H()), 200)["items"] if t["builtin"] and t["key"] == "vat_quarterly")

        def new_job(cid, title, start, end):
            j = ok(api.post(f"/v1/tenants/{T}/jobs", headers=H(), json={"client_id": cid, "title": title, "period_start": start, "period_end": end, "status": "open"}), 201)["id"]
            cl = ok(api.put(f"/v1/tenants/{T}/jobs/{j}/checklist", headers=H(), json={"template_id": vat}), 200)
            for k, v in (("bank_accounts", ["Main current account"]), ("issued_credit_notes", False), ("vat_scheme", "standard")):
                cl = ok(api.post(f"/v1/tenants/{T}/jobs/{j}/requirements/facts", headers=H(), json={"key": k, "value": v, "checklist_version": cl["checklist_version"]}), 200)
            return j

        def client(name, alias):
            cid = ok(api.post(f"/v1/tenants/{T}/clients", headers=H(), json={"name": name}), 201)["id"]
            ok(api.patch(f"/v1/tenants/{T}/clients/{cid}", headers=H(), json={"contact_email": f"accounts@{alias.lower().replace(' ', '-')}.example.test"}), 200)
            ok(api.post(f"/v1/tenants/{T}/clients/{cid}/aliases", headers=H("admin"), json={"alias": alias}), 201)
            return cid

        syn = client(SYN_CLIENT, "Marlowe Dev Trading")
        gcl = client(GOV_CLIENT, "GOVUK stress")
        jobs = [{"id": new_job(syn, f"VAT {q[2]} - Marlowe Dev Trading (SYNTHETIC)", q[0], q[1]), "start": q[0], "end": q[1], "set": "synthetic"} for q in QUARTERS]
        gjob = {"id": new_job(gcl, "VAT Oct-Dec 2025 - GOV.UK stress test", "2025-10-01", "2025-12-31"), "start": "2025-10-01", "end": "2025-12-31", "set": "govuk"}

        keys = {"GEMINI_API_KEY": os.environ["GEMINI_API_KEY"]}

        def put_through(job_id, filename, data):
            """One document, start to finish: upload, intake, extraction (waiting out any backoff, up to 6 minutes). Times are wall clock."""
            t0 = time.perf_counter()
            up = ok(api.post(f"/v1/tenants/{T}/jobs/{job_id}/uploads", params={"filename": filename}, headers=H(), content=data), 202)
            uid = up.get("id") or up.get("upload", {}).get("id")
            t1 = time.perf_counter(); env.drain(); t2 = time.perf_counter()
            u = ok(api.get(f"/v1/tenants/{T}/uploads/{uid}", headers=H()), 200)
            x, outcomes = None, []
            if u["state"] == "clean":
                deadline = time.monotonic() + 360
                while True:
                    outcomes += env.drain_extraction(None, keys=keys, sleep=time.sleep, backoff_base=5.0, backoff_cap=30.0)
                    x = ok(api.get(f"/v1/tenants/{T}/documents/{uid}/extraction", headers=H()), 200)
                    if x["state"] != "pending" or time.monotonic() > deadline: break
                    time.sleep(3)
            t3 = time.perf_counter()
            return {"upload_id": uid, "filename": filename, "upload_state": u["state"], "upload_reason": u.get("reason"), "detected_type": u.get("detected_type"),
                    "pages": u.get("pages"), "extraction": x, "worker_outcomes": outcomes,
                    "seconds": {"upload": round(t1 - t0, 3), "intake": round(t2 - t1, 3), "extraction": round(t3 - t2, 3), "total": round(t3 - t0, 3)}}

        rows = []
        for i, d in enumerate(docs):
            j = jobs[i % 4]
            r = put_through(j["id"], pathlib.Path(d["path"]).name, (ROOT / d["path"]).read_bytes())
            r.update(doc_id=d["id"], job_index=i % 4, job_id=j["id"], set="synthetic")
            rows.append(r)
            print(f"[{i + 1}/{len(docs)}] {d['id']} {d['category']}: {r['upload_state']} {r['upload_reason'] or ''} "
                  f"{(r['extraction'] or {}).get('state', '')} {r['seconds']['total']}s", flush=True)
        for kind, key, path in gov_files:
            r = put_through(gjob["id"], path.name, path.read_bytes())
            r.update(doc_id=key, govuk_kind=kind, job_id=gjob["id"], set="govuk")
            rows.append(r)
            print(f"[gov.uk {kind}] {key}: {r['upload_state']} {r['upload_reason'] or ''} {(r['extraction'] or {}).get('state', '')} {r['seconds']['total']}s", flush=True)

        all_jobs = jobs + [gjob]
        read = lambda j: ok(api.get(f"/v1/tenants/{T}/jobs/{j['id']}/requirements", headers=H()), 200)
        checklists_default = {j["id"]: read(j) for j in all_jobs}
        drafts = {}
        for j in all_jobs:                                   # drafted from the default-policy checklist; never approved, handed off or sent
            r = api.post(f"/v1/tenants/{T}/jobs/{j['id']}/drafts", headers=H(), json={"checklist_version": checklists_default[j["id"]]["checklist_version"]})
            drafts[j["id"]] = {"status_code": r.status_code, "body": r.json()}
        ok(api.put(f"/v1/tenants/{T}/checklist-policy", headers=H("admin"), json={"auto_accept": True, "reason": "offer A eval: throwaway synthetic database"}), 200)
        checklists_auto = {j["id"]: read(j) for j in all_jobs}
        queue = ok(api.get(f"/v1/tenants/{T}/queue", headers=H()), 200)
        out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
        rec = {"created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "manifest": str(MANIFEST.relative_to(ROOT)),
               "manifest_content_sha256": man["content_sha256"], "manifest_version": man["manifest_version"], "config_id": cfg,
               "model": "gemini:gemini-3.5-flash-lite (prompt v3, schema 3)", "scanner": "FakeScanner (ClamAV not installed in this sandbox)",
               "jobs": all_jobs, "rows": rows, "checklists_default_policy": checklists_default, "checklists_auto_accept_policy": checklists_auto,
               "drafts": drafts, "queue_after_auto_policy": queue}
        out.write_text(json.dumps(rec, indent=1, default=str) + "\n")
        print(f"wrote {out}", flush=True)
        if a.hold:
            ok(api.put(f"/v1/tenants/{T}/checklist-policy", headers=H("admin"), json={"auto_accept": False, "reason": "back to the default for the screenshots", "version": 1}), 200)
            srv, _ = demo.serve(env, 8766)
            links = demo.links("http://127.0.0.1:8766")
            (out.parent / "links.local.json").write_text(json.dumps({"links": links, "tenant": str(T), "jobs": all_jobs}, indent=1))
            print("holding; review screen at http://127.0.0.1:8766/review", flush=True)
            while not pathlib.Path(a.hold).exists(): time.sleep(2)
        return 0
    finally:
        if srv: srv.should_exit = True; time.sleep(1)
        try:
            if env: env._dbs.clear() if srv else None; env.close()
        finally:
            if c: c.destroy()
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__": sys.exit(main())
