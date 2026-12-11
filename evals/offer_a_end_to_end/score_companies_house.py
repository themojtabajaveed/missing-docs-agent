"""Offer A eval, part 2, step 3: one CSV row per company tried, and the part-2 numbers with denominators.

  python evals/offer_a_end_to_end/score_companies_house.py --work <dir holding companies_house_{fetch,pipeline,hand_checks}.json> [--pdf-dir <dir>]

Writes results/companies_house_results.csv (the only committed part-2 record: company number, document date, results) and
<work>/companies_house_summary.json. No document bytes or text are written; personal names are not
copied. 'Wrong period' compares the period end the model read with the 'made up to' date the filing history shows, which is the period the job
asked for (its prior-year-accounts item)."""
import argparse, csv, json, pathlib, statistics, sys

HERE = pathlib.Path(__file__).resolve().parent


def text_chars(pdf: pathlib.Path) -> list[int] | None:
    try:
        import pypdf, logging
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        return [len((p.extract_text() or "").strip()) for p in pypdf.PdfReader(str(pdf)).pages]
    except Exception: return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--pdf-dir"); ap.add_argument("--work", required=True)
    a = ap.parse_args(argv)
    W = pathlib.Path(a.work)
    F = json.loads((W / "companies_house_fetch.json").read_text())
    P = {r["company_number"]: r for r in json.loads((W / "companies_house_pipeline.json").read_text())["rows"]}
    hand = json.loads((W / "companies_house_hand_checks.json").read_text())
    rows = []
    for c in F["companies"]:
        r = P.get(c["company_number"]); x = (r or {}).get("extraction") or {}
        f = {g["name"]: g for g in x.get("fields", [])}
        pe = (f.get("period_end") or {}).get("value_date") if (f.get("period_end") or {}).get("status") != "absent" else None
        chars = text_chars(pathlib.Path(a.pdf_dir) / c["file"]) if a.pdf_dir and c.get("file") else None
        item = next((i for i in (r or {}).get("requirements", {}).get("items", []) if i["key"] == "prior_year_accounts"), None) if r else None
        rows.append({
            "company_number": c["company_number"], "latest_accounts_made_up_to": c.get("accounts_made_up_to") or "",
            "fetched_filing": (c.get("fetched_filing") or "")[:60], "fetched_is_accounts": c.get("fetched_is_accounts"),
            "kept_pdf": bool(c.get("file")), "pages": (r or {}).get("pages") or "",
            "readable": "" if chars is None else ("text" if sum(chars) > 50 else "scanned image (no text layer)"),
            "intake": (r or {}).get("upload_state", "not run"), "intake_reason": (r or {}).get("upload_reason") or "",
            "extraction_state": x.get("state", ""), "doc_type": x.get("doc_type", ""), "flags": " ".join(x.get("flags", [])),
            "period_end_read": pe or "", "period_matches_asked": "" if not r else (pe == c.get("accounts_made_up_to")),
            "checklist_item_state": (item or {}).get("state", ""), "checklist_item_reasons": " ".join((item or {}).get("reasons", [])),
            "used_as_evidence_without_person": bool(item and any(e.get("by") != "person" for e in item["evidence"])),
            "chase_draft_status": ((r or {}).get("draft") or {}).get("status_code", ""),
            "hand_checked": c["company_number"] in hand["companies"],
            "hand_values_correct": sum(1 for k, v in hand["companies"].get(c["company_number"], {}).items() if k != "missed" and not v[1].startswith("wrong")) if c["company_number"] in hand["companies"] else "",
            "hand_values_wrong": sum(1 for k, v in hand["companies"].get(c["company_number"], {}).items() if k != "missed" and v[1].startswith("wrong")) if c["company_number"] in hand["companies"] else "",
            "hand_values_missed": len(hand["companies"].get(c["company_number"], {}).get("missed", [])) if c["company_number"] in hand["companies"] else "",
            "seconds_total": ((r or {}).get("seconds") or {}).get("total", "")})
    out = HERE / "results/companies_house_results.csv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    run = [x for x in rows if x["intake"] != "not run"]
    secs = sorted(x["seconds_total"] for x in run)
    S = {"companies_tried": len(rows), "requests": F["requests"], "request_cap": F["rules"]["max_requests"], "stopped": F["stopped"],
         "pdfs_downloaded": sum(bool(c.get("sha256")) for c in F["companies"]), "accounts_pdfs_kept": sum(x["kept_pdf"] for x in rows),
         "non_accounts_downloaded_and_discarded": sum(bool(c.get("discarded_unprocessed")) for c in F["companies"]),
         "companies_with_accounts_on_first_filing_page": sum(bool(c.get("accounts_made_up_to")) for c in F["companies"]),
         "readable_text": sum(x["readable"] == "text" for x in run), "readable_scanned_only": sum(x["readable"].startswith("scanned") for x in run),
         "processed_by_intake": sum(x["intake"] == "clean" for x in run), "rejected_by_intake": sum(x["intake"] == "rejected" for x in run),
         "extraction_states": {s: sum(x["extraction_state"] == s for x in run) for s in sorted({x["extraction_state"] for x in run})},
         "flagged_for_review": sum(x["extraction_state"] == "needs_review" for x in run),
         "used_as_evidence_without_person": sum(x["used_as_evidence_without_person"] for x in run),
         "period_matches_asked": sum(x["period_matches_asked"] is True for x in run), "period_mismatch": sum(x["period_matches_asked"] is False for x in run),
         "hand_checked_pdfs": hand["checked_pdfs"], "hand_summary": hand["summary"],
         "seconds": {"n": len(secs), "min": secs[0], "median": statistics.median(secs), "max": secs[-1]} if secs else None, "rows": rows}
    (W / "companies_house_summary.json").write_text(json.dumps(S, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in S.items() if k != "rows"}, indent=1, default=str))
    return 0


if __name__ == "__main__": sys.exit(main())
