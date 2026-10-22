"""Offer A eval, part 2, step 2: put the public Companies House accounts PDFs through the same product path as run_pipeline.py.

  GEMINI_API_KEY=<key, or a placeholder where a proxy injects it> \
  python evals/offer_a_end_to_end/run_companies_house.py --pdf-dir <dir> --fetch-record <fetch JSON> --out <pipeline JSON outside the repo>

Same throwaway PostgreSQL, same intake worker (FakeScanner), same approved gemini-3.5-flash-lite config (prompt v3), same checklist engine and
chase draft (drafted only). One client and one job per company, on the built-in ltd_year_end template (a regression fixture, not supported for
the pilot: VAT quarterly is the only pilot template, and it has no item that takes accounts). The job's period is the financial year AFTER the
filed accounts, so the filed accounts are exactly what its "prior year accounts" item asks for; the period the job expects them to end on is
the "made up to" date the filing history shows. Filed accounts are public statutory filings, not client bank statements or invoices."""
import argparse, datetime as dt, json, os, pathlib, sys, tempfile, time, shutil

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(ROOT / "scripts")]
HERE = pathlib.Path(__file__).resolve().parent
M4_REPORT = ROOT / "evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z/report.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf-dir", required=True); ap.add_argument("--fetch-record", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not os.environ.get("GEMINI_API_KEY"): raise SystemExit("GEMINI_API_KEY must be set (a placeholder is enough where a proxy injects the key)")
    import mda_support as M
    from mdb import seed, session as S
    from extraction import ops as xops
    from requirements import store

    fetch = json.loads(pathlib.Path(a.fetch_record).read_text())
    cos = [c for c in fetch["companies"] if c.get("fetched_is_accounts") and c.get("file")]
    work = pathlib.Path(tempfile.mkdtemp(prefix="offer-a-ch-"))
    c = env = None
    try:
        c = M.new_cluster()
        env = M.build_database(c, "offerach", work / "store", seed_jobs=False)
        svc = env.conn("mda_service")
        try:
            with S.transaction(svc, "mda_service", S.Identity(S.SYSTEM_PRINCIPAL), switch_role=False) as cur: store.publish_builtins(cur)
            cfg = xops.approve_config(svc, provider="gemini", model="gemini-3.5-flash-lite", key_env="GEMINI_API_KEY", supports_pdf=True, supports_images=True,
                                      report_path=M4_REPORT, approved_by="offer A eval part 2, re-applying the reviewer's approval of the named run (throwaway database)")["config_id"]
        finally: svc.close()
        T = seed.tenant_id("alder")
        H = lambda who="reviewer", **k: M.bearer(seed.user_id("alder", who), **k)
        api = env.client()

        def ok(r, code):
            if r.status_code != code: raise RuntimeError(f"{r.request.method} {r.request.url.path}: {r.status_code} {r.text[:300]}")
            return r.json()

        ok(api.put(f"/v1/tenants/{T}/extraction-policy", headers=H("admin"), json={"config_ids": [cfg]}), 200)
        tpl = next(t for t in ok(api.get(f"/v1/tenants/{T}/requirement-templates", headers=H()), 200)["items"] if t["builtin"] and t["key"] == "ltd_year_end")
        keys = {"GEMINI_API_KEY": os.environ["GEMINI_API_KEY"]}
        rows = []
        for co in cos:
            made = dt.date.fromisoformat(co["accounts_made_up_to"])
            start = made + dt.timedelta(days=1)
            end = dt.date(start.year + 1, start.month, start.day) - dt.timedelta(days=1)
            cid = ok(api.post(f"/v1/tenants/{T}/clients", headers=H(), json={"name": co["name"]}), 201)["id"]
            # a fictional .example.test address (goes nowhere): drafting needs one; nothing is approved or sent, and no company is contacted
            ok(api.patch(f"/v1/tenants/{T}/clients/{cid}", headers=H(), json={"contact_email": f"eval-{co['company_number'].lower()}@example.test"}), 200)
            j = ok(api.post(f"/v1/tenants/{T}/jobs", headers=H(), json={"client_id": cid, "title": f"Year end {end.isoformat()} - {co['name']}",
                                                                       "period_start": start.isoformat(), "period_end": end.isoformat(), "status": "open"}), 201)["id"]
            put = api.put(f"/v1/tenants/{T}/jobs/{j}/checklist", headers=H(), json={"template_id": tpl["id"]})
            # the one fact the filing history settles: this job's year follows filed accounts, so it is not the company's first period. Every other
            # question (loans, stock, employees, ...) is left unanswered: nothing about these companies is invented.
            fact = api.post(f"/v1/tenants/{T}/jobs/{j}/requirements/facts", headers=H(), json={"key": "first_period", "value": False, "checklist_version": put.json()["checklist_version"]})
            data = (pathlib.Path(a.pdf_dir) / co["file"]).read_bytes()
            t0 = time.perf_counter()
            up = ok(api.post(f"/v1/tenants/{T}/jobs/{j}/uploads", params={"filename": co["file"]}, headers=H(), content=data), 202)
            uid = up.get("id")
            t1 = time.perf_counter(); env.drain(); t2 = time.perf_counter()
            u = ok(api.get(f"/v1/tenants/{T}/uploads/{uid}", headers=H()), 200)
            x = None
            if u["state"] == "clean":
                deadline = time.monotonic() + 360
                while True:
                    env.drain_extraction(None, keys=keys, sleep=time.sleep, backoff_base=5.0, backoff_cap=30.0)
                    x = ok(api.get(f"/v1/tenants/{T}/documents/{uid}/extraction", headers=H()), 200)
                    if x["state"] != "pending" or time.monotonic() > deadline: break
                    time.sleep(3)
            t3 = time.perf_counter()
            req = api.get(f"/v1/tenants/{T}/jobs/{j}/requirements", headers=H())
            reqj = req.json() if req.status_code == 200 else {"status_code": req.status_code, "text": req.text[:300]}
            draft = None
            if req.status_code == 200:
                d = api.post(f"/v1/tenants/{T}/jobs/{j}/drafts", headers=H(), json={"checklist_version": reqj["checklist_version"]})
                draft = {"status_code": d.status_code, "subject": d.json().get("subject"), "items": [i["key"] for i in d.json().get("items", [])],
                         "error": None if d.status_code == 201 else d.text[:400]}
            rows.append({"company_number": co["company_number"], "name": co["name"], "file": co["file"], "accounts_made_up_to": co["accounts_made_up_to"],
                         "job_period": [start.isoformat(), end.isoformat()], "checklist_put_status": put.status_code, "fact_first_period_status": fact.status_code,
                         "upload_state": u["state"], "upload_reason": u.get("reason"), "detected_type": u.get("detected_type"), "pages": u.get("pages"),
                         "extraction": x, "requirements": reqj, "draft": draft,
                         "seconds": {"upload": round(t1 - t0, 3), "intake": round(t2 - t1, 3), "extraction": round(t3 - t2, 3), "total": round(t3 - t0, 3)}})
            print(f"{co['company_number']}: {u['state']} {u.get('reason') or ''} {(x or {}).get('state', '')} {(x or {}).get('doc_type', '')} {round(t3 - t0, 1)}s", flush=True)
        out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "model": "gemini:gemini-3.5-flash-lite (prompt v3, schema 3)",
                                   "scanner": "FakeScanner", "template": {k: tpl[k] for k in ("key", "version", "supported_for_pilot")}, "rows": rows}, indent=1, default=str) + "\n")
        print(f"wrote {out}")
        return 0
    finally:
        try:
            if env: env.close()
        finally:
            if c: c.destroy()
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__": sys.exit(main())
