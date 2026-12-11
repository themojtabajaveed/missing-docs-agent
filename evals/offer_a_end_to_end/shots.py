"""Offer A eval, step 4: two screenshots of the review screen while run_pipeline.py --hold serves the eval's throwaway database.

  python evals/offer_a_end_to_end/shots.py --accepted dev-042

1. shots/01_queue_flagged.png: the review queue (default policy: a person accepts every document) with the job holding the --accepted
   document selected: flagged "Wrong period", each candidate document with its problem.
2. shots/02_queue_accepted.png: the same view after the admin turns the practice's automatic-acceptance policy back on, exactly as it was
   when the report's "auto-accept policy" numbers were read: "Accepted so far: <file>" beside the flagged documents.
3. shots/03_evidence_flagged_wrong_period.png: the evidence review of that job (default policy), the finding for one out-of-period document.
Nothing is approved or sent.
Loopback only; every request to another host is refused."""
import argparse, json, pathlib, sys, time
import httpx

HERE = pathlib.Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8766"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--accepted", required=True, help="a dev_v1 document id the automatic policy accepted in the recorded run")
    a = ap.parse_args(argv)
    L = json.loads((HERE / "results/links.local.json").read_text())
    P = json.loads((HERE / "results/pipeline.json").read_text())
    T = L["tenant"]; url = L["links"]["reviewer"].replace("/staff#", "/review#")
    tok = url.split("token=")[1]; hdr = {"Authorization": "Bearer " + tok}
    c = httpx.Client(base_url=f"{BASE}/v1/tenants/{T}", headers=hdr, timeout=30, trust_env=False)
    q = c.get("/queue").json()["items"]
    row = next(r for r in P["rows"] if r.get("doc_id") == a.accepted)
    target_job = row["job_id"]
    flagged = next(x for x in q if x["id"] == target_job)
    admin = {"Authorization": "Bearer " + L["links"]["admin"].split("token=")[1]}
    pol = c.get("/checklist-policy").json()
    if pol.get("auto_accept"):                                        # shot 1 is the default: a person accepts every document
        c.put("/checklist-policy", headers=admin, json={"auto_accept": False, "reason": "offer A eval: default for shot 1", "version": pol["version"]})
    settle = lambda pg: (pg.wait_for_load_state("networkidle"), pg.wait_for_selector(".loading", state="detached", timeout=60000), time.sleep(1))
    from playwright.sync_api import sync_playwright
    out = HERE / "shots"; out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(BASE) else route.abort())
        pg = ctx.new_page()
        pg.goto(url); pg.wait_for_selector("[data-job]", timeout=30000)
        pg.click(f"li[data-job='{flagged['id']}']"); settle(pg)
        pg.screenshot(path=str(out / "01_queue_flagged.png"), full_page=False)
        print("shot 1:", flagged["title"], flagged["exception"]["code"])
        pg.goto(f"{BASE}/review#/job/{target_job}/review"); settle(pg)
        pg.screenshot(path=str(out / "03_evidence_flagged_wrong_period.png"), full_page=True)
        pol = c.get("/checklist-policy").json()
        r = c.put("/checklist-policy", headers=admin, json={"auto_accept": True, "reason": "offer A eval: as in the recorded run", "version": pol["version"]})
        print("policy on:", r.status_code)
        if True:
            pg.goto(f"{BASE}/review#/queue"); pg.reload(); pg.wait_for_selector("[data-job]", timeout=30000)
            pg.click(f"li[data-job='{flagged['id']}']"); settle(pg)
            pg.screenshot(path=str(out / "02_queue_accepted.png"), full_page=False)
            print("shot 2: job", target_job)
        b.close()
    return 0


if __name__ == "__main__": sys.exit(main())
