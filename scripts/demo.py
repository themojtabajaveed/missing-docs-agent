"""A local, synthetic, end-to-end demo of the supervised workflow (M6): upload -> intake -> extraction -> checklist -> gaps -> drafted chase ->
human approval -> hand-off to the reviewer's own mailbox (M8: "Open in Gmail", "Open in mail app", "Copy text"). The system sends nothing.

  MDA_DEMO_CONTACT_EMAIL=<your own address> python scripts/demo.py
                                      the same, with the first fictional client's contact address set to YOUR address, for the founder's
                                      acceptance test (M8 plan section 7): you approve the draft, open it in Gmail and press Send yourself.
                                      The address is read at run time and never written to the repository or the evidence.

  python scripts/demo.py              build a throwaway PostgreSQL 16, seed two fictional practices, put three VAT jobs through the real intake and
                                      extraction workers, start the API on http://127.0.0.1:8765 and print one sign-in link per synthetic user
  python scripts/demo.py --check      the same, then check the screen and the API answer, and stop (used by the tests)

What is real: the database, row-level security, the intake state machine, the parser sandbox, the extraction worker and its evidence checks, the
checklist engine, the draft and approval rules, the staff screen. What is not: the virus scanner is the test FakeScanner (real ClamAV is M3's
evidence), the model is the loopback fake provider (tests/fake_provider.py), and the sign-in links are tokens signed by a key made for this run only
(there is no identity provider yet, R28). Bound to 127.0.0.1 only."""
import argparse, json, os, pathlib, shutil, sys, tempfile, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]


def demo_contact(env=os.environ):
    """The founder's own address for the acceptance test, or None. One plain address only (the same rule the hand-off links use)."""
    v = env.get("MDA_DEMO_CONTACT_EMAIL", "").strip()
    if not v: return None
    from drafts import handoff
    try: return handoff.plain_address(v)
    except handoff.NoLink: raise SystemExit("MDA_DEMO_CONTACT_EMAIL must be one plain email address")


def build(work: pathlib.Path):
    import intake_fixtures as X
    import mda_support as M
    from fake_provider import FakeProvider
    from mdb import seed, session as S
    from extraction import ops as xops
    from requirements import store
    c = M.new_cluster()
    env = M.build_database(c, "demo", work / "store")
    svc = env.conn("mda_service")
    try:
        with S.transaction(svc, "mda_service", S.Identity(S.SYSTEM_PRINCIPAL), switch_role=False) as cur: store.publish_builtins(cur)
        cfg = xops.approve_config(svc, provider="gemini", model="gemini-3.5-flash-lite", key_env="GEMINI_API_KEY", supports_pdf=True, supports_images=True,
                                  report_path=ROOT / "evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z/report.json",
                                  approved_by="local demo, re-applying the reviewer's approval of the named run")["config_id"]
    finally: svc.close()
    T = seed.tenant_id("alder")
    H = lambda who="reviewer": M.bearer(seed.user_id("alder", who))
    api = env.client()
    ok = lambda r, code: r if r.status_code == code else (_ for _ in ()).throw(RuntimeError(f"{r.request.method} {r.request.url.path}: {r.status_code} {r.text[:200]}"))
    ok(api.put(f"/v1/tenants/{T}/extraction-policy", headers=H("admin"), json={"config_ids": [cfg]}), 200)
    vat = next(t["id"] for t in ok(api.get(f"/v1/tenants/{T}/requirement-templates", headers=H()), 200).json()["items"] if t["builtin"] and t["key"] == "vat_quarterly")
    stmt = lambda name, a, b: (["NORTHGATE BANK PLC", f"Statement date: {b}", f"Billed to: {name}", f"Statement period: {a} to {b}", "Balance: £1,000.00"])
    inv = lambda name, d, total, sup="ACME SUPPLIES LTD": [sup, f"Invoice date: {d}", f"Billed to: {name}", f"Total due: {total}", "VAT number: GB123456789"]
    jobs = []
    mine = demo_contact()
    for (cname, ref), plan in zip(seed.CLIENTS, ("gaps", "nearly", "pending")):
        cid = seed.client_id("alder", ref)
        short = cname
        contact = mine if (mine and plan == "gaps") else f"accounts@{ref.lower()}.example.test"
        ok(api.patch(f"/v1/tenants/{T}/clients/{cid}", headers=H(), json={"contact_email": contact}), 200)
        ok(api.post(f"/v1/tenants/{T}/clients/{cid}/aliases", headers=H("admin"), json={"alias": short}), 201)
        j = ok(api.post(f"/v1/tenants/{T}/jobs", headers=H(), json={"client_id": str(cid), "title": f"VAT Q1 2026 - {short}", "period_start": "2026-01-01",
                                                                   "period_end": "2026-03-31", "status": "open"}), 201).json()["id"]
        c_ = ok(api.put(f"/v1/tenants/{T}/jobs/{j}/checklist", headers=H(), json={"template_id": vat}), 200).json()
        for k, v in (("bank_accounts", ["Main current account"]), ("issued_credit_notes", False), ("vat_scheme", "standard")):
            c_ = ok(api.post(f"/v1/tenants/{T}/jobs/{j}/requirements/facts", headers=H(), json={"key": k, "value": v, "checklist_version": c_["checklist_version"]}), 200).json()
        files = {"gaps": [("statement-jan.pdf", stmt(short, "1 January 2026", "31 January 2026")), ("statement-mar.pdf", stmt(short, "1 March 2026", "31 March 2026")),
                          ("invoice-feb.pdf", inv(short, "14 February 2026", "£120.00")), ("invoice-dec-2025.pdf", inv(short, "14 December 2025", "£80.00")),
                          ("invoice-other-business.pdf", inv("Ridgeway Plumbing Ltd", "20 February 2026", "£55.00"))],
                 "nearly": [("statement-q1.pdf", stmt(short, "1 January 2026", "31 March 2026")), ("invoice-jan.pdf", inv(short, "9 January 2026", "£64.20")),
                            ("sales-invoice-001.pdf", [short.upper(), "SALES INVOICE", "Invoice date: 3 February 2026", "Billed to: Ashby Surveyors", "Total due: £950.00"])],
                 "pending": [("photo-of-receipt.pdf", inv(short, "2 March 2026", "£12.00"))]}[plan]
        for name, lines in files:
            ok(api.post(f"/v1/tenants/{T}/jobs/{j}/uploads", params={"filename": name}, headers=H(), content=X.text_pdf([lines])), 202)
        if plan != "pending":
            with FakeProvider() as fake:
                env.drain(); env.drain_extraction(fake.url)
        jobs.append({"id": j, "title": f"VAT Q1 2026 - {short}", "plan": plan, "contact_is_yours": bool(mine and plan == "gaps")})
    return c, env, jobs


def serve(env, port):
    import uvicorn
    srv = uvicorn.Server(uvicorn.Config(env.app(), host="127.0.0.1", port=port, log_level="warning", access_log=False))
    t = threading.Thread(target=srv.run, daemon=True); t.start()
    for _ in range(400):
        if srv.started: break
        time.sleep(0.05)
    if not srv.started: raise RuntimeError("the server did not start")
    return srv, t


def links(base):
    import mda_support as M
    from mdb import seed
    return {who: f"{base}/staff#token={M.KEYS.mint(seed.user_id('alder', who), ttl=8 * 3600)}" for who in ("reviewer", "admin", "readonly")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    work = pathlib.Path(tempfile.mkdtemp(prefix="mda-demo-"))
    c = env = srv = t = None
    try:
        print("building a throwaway synthetic database and putting three jobs through intake and extraction (fake scanner, fake model)...", flush=True)
        c, env, jobs = build(work)
        srv, t = serve(env, a.port)
        base = f"http://127.0.0.1:{a.port}"
        L = links(base)
        if a.check:
            import httpx, mda_support as M
            from mdb import seed
            r = httpx.get(f"{base}/staff"); assert r.status_code == 200 and "script-src 'self'" in r.headers["content-security-policy"], r.status_code
            b = httpx.get(f"{base}/v1/tenants/{seed.tenant_id('alder')}/board", headers=M.bearer(seed.user_id("alder", "reviewer"))).json()
            got = {x["title"]: x["checklist"]["summary"] for x in b["items"] if x["title"].startswith("VAT Q1 2026")}
            assert len(got) == 3 and all(s["missing"] + s["unclear"] > 0 for s in got.values()), got
            print(json.dumps({"ok": True, "jobs": got}, indent=1))
            return 0
        print(f"\nThe staff screen is at {base}/staff (this machine only). Open one of these links in a browser; each signs in one fictional person for 8 hours:")
        for who, url in L.items(): print(f"\n  {who:8} {url}")
        print("\nJobs: " + "; ".join(f"{j['title']} ({j['plan']})" for j in jobs))
        if any(j["contact_is_yours"] for j in jobs):
            print("\nThe first job's client contact is the address in MDA_DEMO_CONTACT_EMAIL. Approve its draft, open it in Gmail and press Send yourself;\n"
                  "the system sends nothing. Every other client uses an .example.test address, which goes nowhere.")
        print("\nPress Ctrl-C to stop. Everything is deleted when the demo stops.", flush=True)
        while True: time.sleep(3600)
    except KeyboardInterrupt: return 0
    finally:
        if srv:
            srv.should_exit = True                     # stop the server (it closes its own pool) before the database goes away
            if t: t.join(15)
        try:
            if env: env._dbs.clear(); env.close()         # the server already closed the pools it opened
        finally:
            if c: c.destroy()
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__": sys.exit(main())
