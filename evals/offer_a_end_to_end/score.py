"""Offer A eval, step 3: score what run_pipeline.py recorded against the dev_v1 labels, and set today's evalkit run beside the recorded ones.

  python evals/offer_a_end_to_end/score.py [--evalkit-run <run dir>]

Reads results/pipeline.json (+ the manifest, + the evalkit runs) and writes results/summary.json and results/tables.md. Every rate is printed
with its numerator and denominator. Definitions (product path):
  processed       intake released the file (state clean) AND the extraction worker finished it (extracted or needs_review)
  unsupported     intake refused the file (state rejected), with the intake's reason
  failed          released, but extraction ended failed_recoverable or was still pending at the 6-minute cap
  auto-accepted   the checklist engine counted the document as evidence WITHOUT a person (by != person). Read twice: default policy and
                  the practice's automatic-acceptance policy turned on
  correct (auto)  every labelled field right (doc_type, date, total, counterparty, addressed_to), issue none, not flagged ambiguous, labelled
                  date inside the job's quarter and labelled type one the item takes
  silent error    auto-accepted and not correct
  human review    processed and not auto-accepted (it sits as a candidate for a person, or the checklist ignores it as not a business record)
  wrong period    a processed document whose LABELLED date is outside its job's quarter (or labelled wrong_year)."""
import argparse, collections, json, pathlib, statistics, sys
from decimal import Decimal

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EARLIER_V3 = ROOT / "evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z"
EARLIER_V2 = ROOT / "evals/m1/runs/dev_v1__gemini-gemini-3.5-flash-lite__20261012T041429Z"
FIELDS = ("doc_type", "date", "total", "counterparty", "addressed_to")
ITEM_TYPES = {"sales_invoices": {"sales_invoice"}, "purchase_invoices": {"purchase_invoice", "purchase_receipt"}}


def frac(k, n): return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "text": f"{k}/{n}" + (f" = {100 * k / n:.1f}%" if n else "")}


def norm(s): return " ".join(str(s).split()).casefold()


def predicted(x: dict) -> dict:
    f = {g["name"]: g for g in x["fields"]}
    val = lambda n, k: (f.get(n) or {}).get(k) if (f.get(n) or {}).get("status") != "absent" else None
    return {"doc_type": x["doc_type"], "date": val("document_date", "value_date"), "total": val("total", "value_amount"),
            "counterparty": val("counterparty", "value_text"), "addressed_to": val("addressed_to", "value_text"),
            "_status": {n: (f.get(n) or {}).get("status") for n in ("document_date", "total", "counterparty", "addressed_to")}}


def outcome(field, truth, pred):
    if truth is None: return "correct_null" if pred is None else "hallucinated"
    if pred is None: return "missed"
    if field == "total": same = abs(Decimal(str(pred)) - Decimal(str(truth))) < Decimal("0.005")
    elif field in ("counterparty", "addressed_to"): same = norm(pred) == norm(truth)
    else: same = str(pred) == str(truth)
    return "correct_value" if same else "wrong_value"


def evidence_by_doc(checklists: dict) -> dict:
    """upload id -> list of (job id, item key, by) for every document the checklist counted as evidence."""
    out = collections.defaultdict(list)
    for jid, c in checklists.items():
        for it in c["items"]:
            for e in it["evidence"]: out[e["document"]].append((jid, it["key"], e.get("by")))
    return out


def candidates_by_doc(checklists: dict) -> dict:
    out = collections.defaultdict(list)
    for jid, c in checklists.items():
        for it in c["items"]:
            for cd in it["candidates"]: out[cd["document"]].append((it["key"], cd["problems"]))
    return out


def evalkit_summary(run_dir: pathlib.Path) -> dict | None:
    p = run_dir / "report.json"
    if not p.exists(): return None
    m = json.loads(p.read_text())["metrics"]; meta = json.loads(p.read_text())["meta"]
    c, rv = m["counts"], m["review"]
    out = {"run": run_dir.name, "manifest_version": meta.get("dataset", {}).get("manifest_version") if isinstance(meta.get("dataset"), dict) else None,
           "counts": {k: c[k] for k in ("manifest_total", "processed", "failed", "unsupported")}, "all_fields": m["all_fields"],
           "auto_accepted": rv["auto_accepted"], "needs_review": rv["needs_review"], "review_rate": rv["review_rate"], "silent_errors": rv["silent_errors"],
           "silent_error_ids": m.get("silent_error_ids"), "latency": m["latency"], "failures": m.get("failures"),
           "fields": {f: {k: v for k, v in d.items() if k in ("correct", "correct_value", "wrong_value", "hallucinated", "missed", "correct_null", "no_prediction")}
                      for f, d in m["fields"].items()}}
    if "evidence" in m: out["v3_states"] = m["evidence"]["states"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pipeline", default=str(HERE / "results/pipeline.json"))
    ap.add_argument("--evalkit-run", default=str(HERE / "results/evalkit_dev_v1__v3__offer_a_20261022"))
    a = ap.parse_args(argv)
    P = json.loads(pathlib.Path(a.pipeline).read_text())
    man = json.loads((ROOT / P["manifest"]).read_text())
    labels = {d["id"]: d for d in man["docs"]}
    jobs = {j["id"]: j for j in P["jobs"]}
    syn = [r for r in P["rows"] if r["set"] == "synthetic"]
    gov = [r for r in P["rows"] if r["set"] == "govuk"]
    ev = {pol: evidence_by_doc(P[f"checklists_{pol}_policy"]) for pol in ("default", "auto_accept")}
    cand = candidates_by_doc(P["checklists_default_policy"])

    # ------------------------------------------------------------ accounting
    def bucket(r):
        if r["upload_state"] != "clean": return "unsupported"
        x = r["extraction"]
        return "processed" if x and x["state"] in ("extracted", "needs_review", "reviewed") else "failed"
    for r in syn + gov: r["_bucket"] = bucket(r)
    acc = collections.Counter(r["_bucket"] for r in syn)
    refusals = collections.Counter((labels[r["doc_id"]]["format"], r["upload_reason"]) for r in syn if r["_bucket"] == "unsupported")
    exp_unsup = [r for r in syn if labels[r["doc_id"]]["expected_outcome"] == "unsupported"]
    exp_extract = [r for r in syn if labels[r["doc_id"]]["expected_outcome"] == "extract"]

    # ------------------------------------------------------------ fields, per processed synthetic document
    per_field = {f: collections.Counter() for f in FIELDS}
    verified_wrong = collections.Counter()
    proc = [r for r in syn if r["_bucket"] == "processed"]
    rows_out = []
    for r in proc:
        lab = labels[r["doc_id"]]; L = lab["labels"]; pr = predicted(r["extraction"])
        truth = {"doc_type": L.get("doc_type"), "date": L.get("date"), "total": L.get("total"), "counterparty": L.get("counterparty"), "addressed_to": L.get("addressed_to")}
        oc = {f: outcome(f, truth[f], pr[f]) for f in FIELDS}
        for f in FIELDS: per_field[f][oc[f]] += 1
        smap = {"date": "document_date", "total": "total", "counterparty": "counterparty", "addressed_to": "addressed_to"}
        for f, s in smap.items():
            if pr["_status"].get(s) == "verified" and oc[f] in ("wrong_value", "hallucinated"): verified_wrong[f] += 1
        j = jobs[r["job_id"]]
        d = L.get("date")
        in_q = bool(d) and j["start"] <= d <= j["end"]
        wrong_period = (L.get("issue") == "wrong_year") or (bool(d) and not in_q)
        all_ok = all(o in ("correct_value", "correct_null") for o in oc.values())
        auto = {pol: [e for e in ev[pol].get(r["upload_id"], []) if e[2] != "person"] for pol in ev}
        def correct_for(e):
            return (all_ok and L.get("issue") == "none" and not lab.get("flags", {}).get("ambiguous_fields") and in_q
                    and L.get("doc_type") in ITEM_TYPES.get(e[1].split("@")[0], set()))
        rows_out.append({"doc_id": r["doc_id"], "category": lab["category"], "job_quarter": f"{j['start']}..{j['end']}", "labelled_date": d,
                         "wrong_period": wrong_period, "extraction_state": r["extraction"]["state"], "fields": oc, "all_fields_correct": all_ok,
                         "auto_default": [e[1] for e in auto["default"]], "auto_on": [e[1] for e in auto["auto_accept"]],
                         "auto_on_correct": [correct_for(e) for e in auto["auto_accept"]], "auto_default_correct": [correct_for(e) for e in auto["default"]],
                         "candidate_problems": cand.get(r["upload_id"], []), "seconds": r["seconds"]})

    def routing(pol):
        key = "auto_on" if pol == "auto_accept" else "auto_default"
        acc_docs = [x for x in rows_out if x[key]]
        ok_docs = [x for x in acc_docs if all(x[key + "_correct"])]
        silent = [x["doc_id"] for x in acc_docs if not all(x[key + "_correct"])]
        return {"auto_accepted": frac(len(acc_docs), len(proc)), "auto_accepted_correct": frac(len(ok_docs), len(acc_docs)),
                "routed_to_human_review": frac(len(proc) - len(acc_docs), len(proc)), "silent_errors": frac(len(silent), len(syn)),
                "silent_error_ids": silent, "auto_accepted_ids": [x["doc_id"] for x in acc_docs]}

    wp = [x for x in rows_out if x["wrong_period"]]
    wp_used = [x["doc_id"] for x in wp if x["auto_on"] or x["auto_default"]]
    wp_flag = [x for x in wp if any("outside_period" in p for _, p in x["candidate_problems"])]
    wp_other = [x for x in wp if x["candidate_problems"] and not any("outside_period" in p for _, p in x["candidate_problems"])]
    wp_none = [x for x in wp if not x["candidate_problems"]]
    inp = [x for x in rows_out if not x["wrong_period"] and x["labelled_date"]]
    inp_false = [x["doc_id"] for x in inp if any("outside_period" in p for _, p in x["candidate_problems"])]

    secs = sorted(r["seconds"]["total"] for r in syn)
    secs_p = sorted(r["seconds"]["total"] for r in proc)
    t = lambda v: {"n": len(v), "min": min(v), "median": round(statistics.median(v), 3), "max": max(v)} if v else None

    cats = collections.defaultdict(lambda: collections.Counter())
    for r in syn:
        c = labels[r["doc_id"]]["category"]; cats[c]["n"] += 1; cats[c][r["_bucket"]] += 1
    for x in rows_out:
        c = cats[x["category"]]; c[x["extraction_state"]] += 1; c["all_fields_correct"] += x["all_fields_correct"]

    expected_fields = sum(per_field[f]["correct_value"] + per_field[f]["wrong_value"] + per_field[f]["missed"] for f in FIELDS)
    extracted_fields = sum(per_field[f]["correct_value"] + per_field[f]["wrong_value"] for f in FIELDS)
    correct_fields = sum(per_field[f]["correct_value"] for f in FIELDS)
    expected_all = sum(1 for d in exp_extract for f in FIELDS if labels[d["doc_id"]]["labels"].get(f) is not None)

    govr = []
    for r in gov:
        x = r["extraction"] or {}
        govr.append({"id": r["doc_id"], "kind": r["govuk_kind"], "intake": r["upload_state"], "reason": r["upload_reason"], "pages": r["pages"],
                     "extraction_state": x.get("state"), "doc_type": x.get("doc_type"),
                     "values_reported": {g["name"]: g.get("value_text") or g.get("value_date") or g.get("value_amount") for g in x.get("fields", []) if g["status"] != "absent"},
                     "used_as_evidence_default": bool(ev["default"].get(r["upload_id"])), "used_as_evidence_auto": bool(ev["auto_accept"].get(r["upload_id"])),
                     "seconds": r["seconds"]["total"]})

    drafts = {}
    for jid, d in P["drafts"].items():
        b = d["body"]
        drafts[jobs[jid]["set"] + ":" + jobs[jid]["start"]] = {"status_code": d["status_code"], "subject": b.get("subject"), "items": [i["key"] for i in b.get("items", [])],
                                                               "approved_or_sent": False, "recipient": b.get("recipient")}
    checklist_summ = {pol: {jobs[j]["set"] + ":" + jobs[j]["start"]: c["summary"] for j, c in P[f"checklists_{pol}_policy"].items()} for pol in ("default", "auto_accept")}
    queue = [{"title": q["title"], "lane": q["lane"], "group": q["group"], "exception": q["exception"]["code"]} for q in P["queue_after_auto_policy"]["items"]]

    S = {"source": {"pipeline": str(pathlib.Path(a.pipeline).relative_to(ROOT)), "created_utc": P["created_utc"], "model": P["model"], "scanner": P["scanner"],
                    "manifest_version": P["manifest_version"], "manifest_content_sha256": P["manifest_content_sha256"]},
         "synthetic": {"documents_in": len(syn), "accounting": dict(acc), "reconciled": sum(acc.values()) == len(syn),
                       "refusals_by_format_reason": {f"{k[0]}:{k[1]}": v for k, v in sorted(refusals.items())},
                       "expected_unsupported_refused": frac(sum(r["_bucket"] == "unsupported" for r in exp_unsup), len(exp_unsup)),
                       "expected_extractable_processed": frac(sum(r["_bucket"] == "processed" for r in exp_extract), len(exp_extract)),
                       "extraction_states": dict(collections.Counter(x["extraction_state"] for x in rows_out)),
                       "fields": {f: dict(per_field[f]) for f in FIELDS}, "verified_but_wrong": dict(verified_wrong),
                       "fields_extracted_vs_expected_on_processed": {"expected_non_null": expected_fields, "extracted_non_null": extracted_fields, "correct": correct_fields},
                       "fields_expected_on_all_extractable_docs": expected_all,
                       "all_fields_correct": frac(sum(x["all_fields_correct"] for x in rows_out), len(proc)),
                       "routing_default_policy": routing("default"), "routing_auto_accept_policy": routing("auto_accept"),
                       "wrong_period": {"processed_wrong_period_docs": len(wp), "used_as_evidence": wp_used, "flagged_outside_period": len(wp_flag),
                                        "held_for_other_problems": len(wp_other), "not_a_candidate": [x["doc_id"] for x in wp_none],
                                        "in_period_docs_with_a_date": len(inp), "in_period_wrongly_flagged_outside": inp_false},
                       "seconds_per_document_all": t(secs), "seconds_per_document_processed": t(secs_p),
                       "by_category": {k: dict(v) for k, v in sorted(cats.items())}, "checklists": checklist_summ, "drafts": drafts, "queue": queue},
         "govuk": {"documents_in": len(gov), "fetched_as_is": sum(r["kind"] == "fetched" for r in govr), "derived_renderings": sum(r["kind"] == "derived" for r in govr),
                   "rows": govr, "seconds": t(sorted(r["seconds"] for r in govr))},
         "evalkit_today": evalkit_summary(pathlib.Path(a.evalkit_run)), "evalkit_earlier_v3": evalkit_summary(EARLIER_V3), "evalkit_earlier_v2": evalkit_summary(EARLIER_V2),
         "per_document": rows_out}
    (HERE / "results/summary.json").write_text(json.dumps(S, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in S["synthetic"].items() if k not in ("by_category",)}, indent=1, default=str))
    return 0


if __name__ == "__main__": sys.exit(main())
