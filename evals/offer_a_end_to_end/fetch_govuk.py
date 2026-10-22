"""Offer A eval, step 1: which public gov.uk documents can this sandbox actually fetch?

  python evals/offer_a_end_to_end/fetch_govuk.py --out <empty directory outside the repo>

Tries a fixed list of public URLs (HMRC form pages, guidance pages, the content API and the PDF attachments those pages link to), records for each
one the HTTP status, final URL, content type, size and sha256, and saves the bytes that arrived into --out. Nothing is retried, rewritten or
invented: a URL either returned a document or it did not. The fetched files are public guidance and blank forms published by HMRC and GOV.UK,
not client documents. They are not committed (the record of what arrived, with hashes, is committed as govuk_fetch.json).

With --render, each fetched HTML page is also printed to PDF by headless Chromium from the bytes that arrived (no network: every sub-request
is refused, so no stylesheet or script loads). Those PDFs are DERIVED renderings of a real page, reported as their own set and never counted
as fetched documents."""
import argparse, datetime as dt, hashlib, json, pathlib, re, sys

import httpx

HERE = pathlib.Path(__file__).resolve().parent

# (id, url, what it is). The PDF URLs are the attachments the gov.uk content API listed for the form pages above them on 22 Oct 2026.
CANDIDATES = [
    ("keeping-vat-records", "https://www.gov.uk/charge-reclaim-record-vat/keeping-vat-records", "guidance page (the source the VAT template cites)"),
    ("p45-p60-p11d", "https://www.gov.uk/paye-forms-p45-p60-p11d", "guidance page on P45, P60, P11D"),
    ("sa302", "https://www.gov.uk/sa302-tax-calculation", "guidance page on the SA302 tax calculation"),
    ("vat-notice-700", "https://www.gov.uk/guidance/vat-guide-notice-700", "VAT Notice 700 (guidance)"),
    ("self-assessment-tax-returns", "https://www.gov.uk/self-assessment-tax-returns", "guidance page"),
    ("sa102-page", "https://www.gov.uk/government/publications/self-assessment-employment-sa102", "form publication page (SA102)"),
    ("sa103s-page", "https://www.gov.uk/government/publications/self-assessment-self-employment-short-sa103s", "form publication page (SA103S)"),
    ("vat68-page", "https://www.gov.uk/government/publications/vat-request-for-transfer-of-a-registration-number-vat68", "form publication page (VAT68)"),
    ("sa102-api", "https://www.gov.uk/api/content/government/publications/self-assessment-employment-sa102", "content API JSON for SA102"),
    ("sa102-pdf", "https://assets.publishing.service.gov.uk/media/69bd6a7a7e02b81c0d1c75ae/SA102-2026.pdf", "SA102 blank form PDF"),
    ("sa103s-pdf", "https://assets.publishing.service.gov.uk/media/69c12ae013101e9908704a53/SA103S-2026.pdf", "SA103S blank form PDF"),
    ("sa105-pdf", "https://assets.publishing.service.gov.uk/media/69cd19d6eafd66b876458ba9/SA105_2026_v0.1.pdf", "SA105 blank form PDF"),
    ("p11d-ws2-pdf", "https://assets.publishing.service.gov.uk/media/69afd36fd620c14fa183ef25/P11D_WS2_25_26.pdf", "P11D WS2 worksheet PDF"),
    ("vat68-pdf", "https://assets.publishing.service.gov.uk/media/6a55f456c3d64d94cacab91b/VAT68.pdf", "VAT68 blank form PDF"),
    ("sa102-pdf-via-www", "https://www.gov.uk/media/69bd6a7a7e02b81c0d1c75ae/SA102-2026.pdf", "the SA102 PDF path tried on www.gov.uk instead"),
]


def fetch(url: str) -> dict:
    rec = {"url": url}
    try:
        with httpx.Client(follow_redirects=True, timeout=30, headers={"user-agent": "missing-docs-agent offer-a eval (read-only)"}) as c:
            r = c.get(url)
        rec.update(status=r.status_code, final_url=str(r.url), content_type=r.headers.get("content-type"), bytes=len(r.content),
                   sha256=hashlib.sha256(r.content).hexdigest(), redirects=[str(h.url) for h in r.history])
        return rec | {"_body": r.content}
    except httpx.HTTPError as e:
        return rec | {"status": None, "error": f"{type(e).__name__}: {str(e)[:160]}"}


def ext(ct: str | None) -> str:
    ct = (ct or "").split(";")[0].strip()
    return {"text/html": ".html", "application/json": ".json", "application/pdf": ".pdf"}.get(ct, ".bin")


def render(htmls: list[pathlib.Path], out: pathlib.Path) -> list[dict]:
    from playwright.sync_api import sync_playwright
    done = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(java_script_enabled=False)
        ctx.route("**/*", lambda route: route.abort())                     # nothing loads: the page is printed from the fetched bytes only
        for h in htmls:
            pg = ctx.new_page()
            pg.set_content(h.read_text(encoding="utf-8", errors="replace"), wait_until="domcontentloaded")
            pdf = out / (h.stem + ".rendered.pdf")
            pg.pdf(path=str(pdf), format="A4")
            data = pdf.read_bytes()
            done.append({"from": h.name, "file": pdf.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            pg.close()
        b.close()
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="directory for the fetched bytes (outside the repository)")
    ap.add_argument("--render", action="store_true", help="also print each fetched HTML page to PDF (derived set)")
    ap.add_argument("--record", default=str(HERE / "govuk_fetch.json"))
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    recs = []
    for key, url, what in CANDIDATES:
        r = fetch(url)
        body = r.pop("_body", None)
        r.update(id=key, what=what, fetched=bool(body) and r.get("status") == 200)
        if r["fetched"]:
            f = out / (key + ext(r.get("content_type"))); f.write_bytes(body); r["file"] = f.name
        recs.append(r)
        print(f"{'OK  ' if r['fetched'] else 'FAIL'} {r.get('status')} {url}  {r.get('error', '')}", flush=True)
    rendered = render(sorted(out.glob("*.html")), out) if a.render else []
    record = {"fetched_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "tried": len(recs), "fetched": sum(r["fetched"] for r in recs),
              "note": "Public HMRC/GOV.UK guidance and blank forms. Not client documents. Bytes are not committed; hashes are.",
              "results": recs, "derived_renderings": rendered}
    pathlib.Path(a.record).write_text(json.dumps(record, indent=1) + "\n")
    print(f"fetched {record['fetched']}/{record['tried']}; rendered {len(rendered)} derived PDFs; record {a.record}")
    return 0


if __name__ == "__main__": sys.exit(main())
