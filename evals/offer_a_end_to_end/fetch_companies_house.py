"""Offer A eval, part 2, step 1: fetch the latest filed accounts PDF of a few small active UK limited companies from the PUBLIC Companies House
website, read-only, politely.

  python evals/offer_a_end_to_end/fetch_companies_house.py --out <empty directory outside the repo> [--query bookkeeping] [--max-companies 25]

Rules this script enforces (the founder's, 22 Oct 2026):
  - the public website only (find-and-update.company-information.service.gov.uk and the hosts its own "View PDF" link redirects to); no API key,
    no account, no secret of any kind
  - one request at a time, at least 2 seconds between any two requests, at most 40 requests in total, EVERY redirect hop counted as a request
  - a plain user agent that says who is asking
  - stop at once on any block or challenge (HTTP 403/429/503, or a page that asks to prove you are human)
  - PDFs and the full fetch record are written outside the repository (--out, --record); only results/companies_house_results.csv is committed
Nothing is posted, no company or person is contacted."""
import argparse, datetime as dt, hashlib, html, json, pathlib, re, sys, time, urllib.parse

import httpx

HERE = pathlib.Path(__file__).resolve().parent
SITE = "https://find-and-update.company-information.service.gov.uk"
UA = "missing-docs-agent-offer-a-eval/1.0 (read-only evaluation of public filed accounts; low rate; contact via GitHub repo owner)"
MAX_REQUESTS, GAP = 40, 2.0
CHALLENGE = re.compile(r"captcha|are you a robot|verify you are human|unusual traffic|access denied|request blocked", re.I)


class Stop(Exception): pass


class Polite:
    def __init__(self, raw_dir: pathlib.Path):
        self.n, self.last, self.log, self.raw_dir = 0, 0.0, [], raw_dir
        self.c = httpx.Client(follow_redirects=False, timeout=60, headers={"user-agent": UA, "accept-language": "en-GB"})

    def get(self, url: str, budget_left_needed: int = 1) -> httpx.Response:
        """One GET, no automatic redirects. Raises Stop on the request cap, a block or a challenge."""
        if self.n + 1 > MAX_REQUESTS: raise Stop(f"request cap {MAX_REQUESTS} reached")
        wait = self.last + GAP - time.monotonic()
        if wait > 0: time.sleep(wait)
        self.n += 1
        try: r = self.c.get(url)
        finally: self.last = time.monotonic()
        host = urllib.parse.urlsplit(url).hostname
        self.log.append({"n": self.n, "host": host, "path": urllib.parse.urlsplit(url).path[:120], "status": r.status_code,
                         "content_type": r.headers.get("content-type", "")[:60], "bytes": len(r.content)})
        if "html" in r.headers.get("content-type", ""): (self.raw_dir / f"page_{self.n:02d}.html").write_bytes(r.content)   # kept in the sandbox to re-parse offline
        if r.status_code in (403, 429, 503): raise Stop(f"blocked: HTTP {r.status_code} from {host}")
        if "html" in r.headers.get("content-type", "") and CHALLENGE.search(r.text[:20000]): raise Stop(f"challenge page from {host}")
        return r

    def follow(self, url: str, max_hops: int = 4) -> httpx.Response:
        for _ in range(max_hops):
            r = self.get(url)
            if r.status_code not in (301, 302, 303, 307, 308): return r
            url = urllib.parse.urljoin(url, r.headers["location"])
        raise Stop("too many redirects")


def parse_search(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r'<li class="type-company">(.*?)</li>', text, re.S):
        block = m.group(1)
        link = re.search(r'href="/company/([A-Z0-9]{8})"[^>]*>(.*?)</a>', block, re.S)
        if not link: continue
        meta = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", block)).split())
        out.append({"company_number": link.group(1), "name": " ".join(html.unescape(re.sub(r"<[^>]+>", "", link.group(2))).split()),
                    "active": " - Incorporated" in meta and "Dissolved" not in meta, "search_meta": meta[:200]})
    return out


def parse_filing_history(text: str, number: str) -> dict:
    for row in re.finditer(r"<tr[^>]*>(.*?)</tr>", text, re.S):
        cells = row.group(1)
        pdf = re.search(r'href="(/company/%s/filing-history/[^"]+/document\?format=pdf[^"]*)"' % number, cells)
        if not pdf: continue
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", cells)).split())
        # the site ignores ?category=accounts for some companies and lists every filing: only an accounts filing counts (the first run of this
        # script lacked this check and downloaded 9 non-accounts PDFs, which were deleted unprocessed; see REPORT.md)
        if not re.search(r"accounts made up to", text, re.I): continue
        made = re.search(r"made up to (\d{1,2} \w+ \d{4})", text)
        filed = re.search(r"^(\d{1,2} \w{3} \d{4})", text)
        return {"description": text[:220], "made_up_to": dt.datetime.strptime(made.group(1), "%d %B %Y").date().isoformat() if made else None,
                "filed_on": filed.group(1) if filed else None, "pdf_path": html.unescape(pdf.group(1))}
    return {"error": "no accounts filing with a PDF link on the first page"}


def latest_accounts(p: Polite, number: str) -> dict:
    r = p.follow(f"{SITE}/company/{number}/filing-history?category=accounts")
    if r.status_code != 200: return {"error": f"filing history HTTP {r.status_code}"}
    return parse_filing_history(r.text, number)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True); ap.add_argument("--query", default="bookkeeping"); ap.add_argument("--max-companies", type=int, default=25)
    ap.add_argument("--record", required=True, help="fetch record (JSON), outside the repository")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    raw = out / "raw_pages"; raw.mkdir(exist_ok=True)
    p = Polite(raw); rec = {"started_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "user_agent": UA, "query": a.query,
                         "rules": {"max_requests": MAX_REQUESTS, "min_gap_seconds": GAP, "redirect_hops_counted": True}, "companies": [], "stopped": None}
    hops_per_company = 4                                                   # filing history + up to 3 hops for the PDF; refined after the first PDF
    try:
        rr = p.follow(f"{SITE}/robots.txt")
        robots = rr.text if rr.status_code == 200 else ""                  # 404: no robots.txt, so nothing is disallowed (recorded as such)
        rec["robots_status"] = rr.status_code
        rec["robots_txt"] = robots[:2000]
        import urllib.robotparser
        rp = urllib.robotparser.RobotFileParser(); rp.parse(robots.splitlines())
        for path in ("/search/companies?q=x", "/company/00000000/filing-history"):
            if not rp.can_fetch(UA, SITE + path): raise Stop(f"robots.txt disallows {path}")
        found = parse_search(p.follow(f"{SITE}/search/companies?q={urllib.parse.quote(a.query)}").text)
        rec["search_results"] = len(found)
        if not found: raise Stop("the search page was not recognised (saved under raw_pages for inspection)")
        for co in [c for c in found if c["active"]][: a.max_companies]:
            if p.n + hops_per_company > MAX_REQUESTS: rec["stopped"] = f"not enough of the {MAX_REQUESTS}-request budget left for another company"; break
            row = {**co}; rec["companies"].append(row)
            acc = latest_accounts(p, co["company_number"]); row.update(acc)
            if acc.get("error"):
                if len(rec["companies"]) == 1: raise Stop("the first filing-history page was not recognised (saved under raw_pages); stopping rather than spending requests")
                continue
            n0 = p.n
            r = p.follow(SITE + acc["pdf_path"])
            row["pdf_hops"] = p.n - n0; hops_per_company = 1 + row["pdf_hops"]
            row["pdf_status"], row["pdf_content_type"] = r.status_code, r.headers.get("content-type", "")
            if r.status_code == 200 and r.content.startswith(b"%PDF"):
                f = out / f"{co['company_number']}_accounts_{acc['made_up_to'] or 'unknown'}.pdf"; f.write_bytes(r.content)
                row.update(fetched=True, file=f.name, bytes=len(r.content), sha256=hashlib.sha256(r.content).hexdigest())
            else: row["fetched"] = False
            print(f"{co['company_number']} {co['name'][:40]:40} made up to {acc['made_up_to']}: {'PDF ' + str(row.get('bytes')) if row['fetched'] else 'no PDF'} "
                  f"(requests so far {p.n})", flush=True)
    except Stop as e:
        rec["stopped"] = str(e); print("STOPPED:", e, flush=True)
    rec.update(requests=p.n, request_log=p.log, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               tried=len(rec["companies"]), fetched=sum(bool(c.get("fetched")) for c in rec["companies"]))
    pathlib.Path(a.record).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.record).write_text(json.dumps(rec, indent=1) + "\n")
    print(f"companies tried {rec['tried']}, PDFs fetched {rec['fetched']}, requests {p.n}/{MAX_REQUESTS}; record {a.record}")
    return 0


if __name__ == "__main__": sys.exit(main())
