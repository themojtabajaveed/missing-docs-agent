"""Human-readable report from a report dict. Presentation only: every number comes from metrics.score().

Every score is printed twice: on ALL documents (raw), and with the documented exclusion removed (data/eval/exclusions/). The exclusion, its
reason and its date are printed at the top and again under Limits; when nothing is excluded the report says so instead of staying silent."""
from . import metrics


def pct(x): return "n/a" if x is None else f"{x * 100:.1f}%"
def ci(x): return "" if not x else f" (95% CI {x[0] * 100:.0f}-{x[1] * 100:.0f}%)"


def _views(rep):
    mt, ex = rep["metrics"], rep.get("metrics_excluded"); x = rep.get("exclusion")
    if ex is None or x is None: return [("all documents", mt)], None
    return [(f"all {mt['counts']['manifest_total']} documents (raw)", mt), (f"excluding {x['n']} ({mt['counts']['manifest_total'] - x['n']} left)", ex)], x


def _exclusion_block(x, ds):
    if x is None:
        return ["## Exclusion", "", "- **No exclusion was evaluated for this report**, so each score below appears once, on all documents.", ""]
    if not x["n"]:
        return ["## Exclusion", "", f"- **Nothing is excluded for `{ds['name']}`**: no list in `data/eval/exclusions/` covers this set. Both views below are therefore identical.", ""]
    L = ["## Exclusion (applied at scoring and reporting time only)", "",
         f"- **{x['n']} of {x['of']} documents are excluded from the second view** of every score below. The first view is the raw score on all documents.",
         f"- They are NOT removed from the set: {x['applied']}. They were sent to the provider like every other document, and they count in the raw view.",
         f"- Excluded by category: `{x['by_category']}`"]
    for li in x["lists"]:
        L += [f"- List `{li['name']}` (`{li['path']}`), decided {li['decided_on']} by {li['decided_by']}; {li['n']} documents here.",
              f"  - Why: {li['why']}", f"  - Evidence: `{li['evidence']}`", f"  - Retired when: {li['retire_when']}", f"  - Not covered: {li['not_covered']}"]
    L += [f"- Excluded ids (one-line reason for each in the list file): {', '.join(f'`{i}`' for i in x['ids'])}", ""]
    return L


def to_markdown(rep, max_errors=40):
    meta = rep["meta"]; ds = meta["dataset"]; kind = meta["evidence_kind"]
    V, x = _views(rep); mt = V[0][1]; c = mt["counts"]; excl_ids = set((x or {}).get("ids", {}))
    tag = lambda i: " **[excluded]**" if i in excl_ids else ""
    banner = {"offline_baseline_not_ai": "OFFLINE REGEX BASELINE. This is not an AI model and says nothing about LLM accuracy; it is a floor and a harness check.",
              "harness_selftest_oracle": "HARNESS SELF-TEST WITH AN ORACLE PROVIDER. It returns the labels it is handed, so it tests the harness, not any model.",
              "live": "LIVE PROVIDER RUN on synthetic documents."}[kind]
    L = [f"# Evaluation report: {ds['name']} / {meta['provider_spec']}", "", f"> **{banner}**", ""]
    if rep.get("addendum"): L += [f"> **Addendum.** {rep['addendum']['note']}", ""]
    if x and x["n"]: L += [f"> **Every score is printed twice: raw on all {c['manifest_total']} documents, and with {x['n']} documented exclusions removed. See Exclusion below.**", ""]
    L += [f"- Run `{meta['run_id']}` at {meta['created_utc']}; code commit `{(meta['code']['commit'] or 'unknown')[:10]}`{' (working tree dirty)' if meta['code']['dirty'] else ''}",
          f"- Dataset `{ds['name']}` ({ds['split']}), manifest v{ds['manifest_version']}, content sha256 `{ds['content_sha256'][:16]}`, **{ds['samples']} documents**, synthetic only, client `{ds['client']}`, period {ds['period'][0]} to {ds['period'][1]}",
          f"- Labels: {ds['label_provenance']}",
          f"- Provider `{meta['provider_name']}`, model IDs `{meta['model_ids']}`; prompt {meta['prompt']['version']} (system prompt sha256 `{meta['prompt']['system_sha256'][:16]}`)",
          f"- Auto-accept confidence floor {meta['threshold']['auto_accept_min_confidence']} ({meta['threshold']['source']})", ""]
    L += _exclusion_block(x, ds)

    L += ["## Accounting (every document is in exactly one bucket)", ""]
    for name, v in V:
        k = v["counts"]; pc = v["processing_coverage"]
        L += [f"- **{name}**: manifest total **{k['manifest_total']}** = processed **{k['processed']}** + failed **{k['failed']}** + unsupported **{k['unsupported']}**. Reconciled: **{'YES' if v['reconciliation']['ok'] else 'NO'}** ({v['reconciliation']['identity']})"]
        L += [f"  - PROBLEM: {p}" for p in v["reconciliation"]["problems"]]
        L += [f"  - Expected extractable {k['expected_extract']}; processing coverage **{pct(pc['rate'])}** ({pc['processed']}/{pc['of']}){ci(pc['ci95'])}",
              f"  - Expected unsupported {k['expected_unsupported']}; refused for the expected reason **{k['expected_unsupported_handled_correctly']}**; not refused or wrong reason **{k['expected_unsupported_not_refused_or_wrong_reason']}**",
              f"  - Failure and refusal reasons: `{k['reasons']}`"]
    L += ["", "## Field accuracy", "", "End-to-end divides by all expected-extractable documents in the view (a failure counts as wrong). Conditional divides by processed documents only.", "",
          "| field | view | correct | of | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in mt["fields"]:
        for name, v in V:
            fv = v["fields"][f]; k = fv["counts"]
            L.append(f"| {f} | {name} | {fv['correct']} | {v['counts']['expected_extract']} | {pct(fv['end_to_end'])}{ci(fv['end_to_end_ci95'])} | {pct(fv['conditional'])} | " + " | ".join(str(k[o]) for o in metrics.OUTCOMES) + " |")
    L += [""]
    for name, v in V:
        a = v["all_fields"]
        L.append(f"- **All four fields correct, {name}:** {a['correct']}/{v['counts']['expected_extract']} end-to-end = **{pct(a['end_to_end'])}**{ci(a['end_to_end_ci95'])}; conditional on processed = {pct(a['conditional'])}.")

    cls = list(metrics.ISSUE_CLASSES) + ["no_prediction"]
    L += ["", "## Issue detection (wrong year / wrong client / not a business document)", "", "Rows are the true issue, columns the predicted one (from the rule check on the extraction).", "",
          "| view | true \\ predicted | " + " | ".join(cls) + " |", "|---|---|" + "---|" * len(cls)]
    for name, v in V:
        for t, row in v["issues"]["confusion"].items(): L.append(f"| {name} | {t} | " + " | ".join(str(row[k]) for k in cls) + " |")
    L += ["", "| class | view | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |", "|---|---|---|---|---|---|---|---|"]
    for t in mt["issues"]["per_class"]:
        for name, v in V:
            p = v["issues"]["per_class"][t]
            L.append(f"| {t} | {name} | {p['tp']} | {p['predicted']} | {p['truth']} | {pct(p['precision'])} | {pct(p['recall_end_to_end'])} | {pct(p['recall_conditional'])} |")
    L += [""]
    for name, v in V:
        im, fa = v["issues"]["issue_missed_as_none"], v["issues"]["false_alarm"]
        L += [f"- **{name}**: real problem called fine (safety-relevant) **{im['count']}/{im['of']}** = {pct(im['rate'])} of processed problem documents; false alarm (fine document flagged) {fa['count']}/{fa['of']} = {pct(fa['rate'])}"]

    L += ["", "## Review load and silent errors", ""]
    for name, v in V:
        r = v["review"]
        L += [f"- **{name}**: auto-accepted **{r['auto_accepted']}**; sent to a person **{r['needs_review']}**; review rate **{pct(r['review_rate'])}**; "
              f"silent errors (auto-accepted but wrong) **{r['silent_errors']}** = {pct(r['silent_error_rate_of_auto_accepted'])} of auto-accepted, {pct(r['silent_error_rate_of_all'])} of all documents"]
    L += [f"- Definition: {mt['review']['definition']}", "", "## Latency, tokens, cost", ""]
    for name, v in V:
        lt, tc = v["latency"], v["tokens_and_cost"]
        L += [f"- **{name}**: latency over {lt['n']} provider calls p50 {lt['p50_ms']} ms, p95 {lt['p95_ms']} ms, max {lt['max_ms']} ms; tokens over {tc['calls_with_usage']}/{tc['calls']} calls that reported usage "
              f"{tc['input_tokens']} in, {tc['output_tokens']} out; cost {'USD ' + str(tc['usd']) if tc['usd'] is not None else 'not computed'}. {tc['note']}"]

    L += ["", "## By category", "", "| category | view | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |", "|---|---|---|---|---|---|---|---|"]
    for k in sorted(mt["by_category"]):
        for name, v in V:
            b = v["by_category"].get(k)
            L.append(f"| {k} | {name} | " + (f"{b['n']} | {b['processed']} | {b['failed']} | {b['unsupported']} | {b['all_fields_correct']} | {pct(b['all_fields_accuracy_end_to_end'])} |" if b else "0 | - | - | - | - | all excluded |"))

    note = " Ids marked **[excluded]** count in the raw view only." if excl_ids else ""
    L += ["", f"## Failures and refusals ({len(mt['failures'])} raw){note}", ""]
    L += [f"- `{f['id']}`{tag(f['id'])} [{f['category']}] {f['status']}: {f['reason']}" + (f" - {f['detail'][:140]}" if f["detail"] else "") for f in mt["failures"]] or ["- none"]
    L += ["", f"## Field errors ({len(mt['field_errors'])} raw; first {max_errors}, all are in report.json){note}", ""]
    L += [f"- `{e['id']}`{tag(e['id'])} [{e['category']}] {e['field']}: {e['outcome']}, truth {e['truth']!r}, predicted {e['predicted']!r}" for e in mt["field_errors"][:max_errors]] or ["- none"]
    L += ["", f"## Issue errors ({len(mt['issue_errors'])} raw){note}", ""] + ([f"- `{e['id']}`{tag(e['id'])} [{e['category']}] truth {e['truth']}, predicted {e['predicted']}" for e in mt["issue_errors"][:max_errors]] or ["- none"])

    L += ["", "## Limits of this report", ""]
    if x and x["n"]:
        names = ", ".join("`" + li["name"] + "` of " + li["decided_on"] for li in x["lists"])
        L += [f"- **Exclusion:** {x['n']} documents are left out of the second view of every score (lists: {names}). "
              "The first view always includes them. Neither view alone is the whole picture."]
        L += [f"- **Product limit (not a fixture issue):** {li['product_finding']}" for li in x["lists"]]
    L += ["- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.",
          "- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.", "- Cost is only as good as the prices supplied; none are assumed."]
    if meta.get("provider_tier"): L.append(f"- Provider billing tier: {meta['provider_tier']}")
    return "\n".join(L + [""])
