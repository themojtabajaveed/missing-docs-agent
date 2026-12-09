"""Documented scoring exclusions (data/eval/exclusions/*.json). Applied ONLY when scoring and reporting.

No document, label or manifest entry is ever changed by an exclusion: the documents stay in their manifests, are still sent in every run, and
still count in the raw score. Every score is then printed twice: raw on all documents, and with the excluded documents removed (the same scorer,
run on the manifest minus the list). A number with a hidden exclusion is worse than no number, so an exclusion is never applied silently.

Binding: an entry names a document by split (manifest name), id and sha256, and applies only when all three match. A listed id whose bytes have
changed (for example after the fixtures it describes are rewritten) makes loading refuse: a stale list must be retired in a reviewed change, it
can never be half-applied."""
import json, pathlib, re
from . import ROOT

DIR = ROOT / "data" / "eval" / "exclusions"
REQUIRED = ("name", "format", "decided_on", "decided_by", "scope", "rule", "why", "evidence", "product_finding", "retire_when", "not_covered", "entries")
ENTRY = ("split", "id", "path", "sha256", "category", "reason")


class ExclusionError(SystemExit):
    """Raised before any provider call or scoring when an exclusion list is malformed or stale."""


def problems(x: dict) -> list[str]:
    p = [f"lacks '{k}'" for k in REQUIRED if k not in x]
    if p: return p
    if x["format"] != 1: p.append(f"format {x['format']!r} is not 1")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(x["decided_on"])): p.append(f"decided_on {x['decided_on']!r} is not a date")
    if not x["entries"]: p.append("has no entries")
    seen = set()
    for i, e in enumerate(x["entries"]):
        for k in ENTRY:
            if not e.get(k): p.append(f"entry {i} lacks '{k}'")
        key = (e.get("split"), e.get("id"))
        if key in seen: p.append(f"entry {i}: {key} listed twice")
        seen.add(key)
        if "\n" in str(e.get("reason", "")): p.append(f"entry {i}: reason must be one line")
    return p


def load_all(d=DIR) -> list[dict]:
    out = []
    for f in sorted(pathlib.Path(d).glob("*.json")):
        x = json.loads(f.read_text()); pr = problems(x)
        if pr: raise ExclusionError(f"exclusion list {f.name} is invalid, nothing was scored:\n  " + "\n  ".join(pr))
        if x["name"] != f.stem: raise ExclusionError(f"exclusion list {f.name} names itself {x['name']!r}; the file name must match")
        x["_path"] = str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f)
        out.append(x)
    return out


def applicable(m: dict, lists: list[dict] | None = None) -> dict:
    """The exclusion that applies to manifest `m`: {"ids": {id: reason}, "lists": [...], "n": int, ...}. Raises ExclusionError if any entry for this
    split is stale (id missing from the manifest, or present with different bytes). An empty result still says, in the report, that nothing was excluded."""
    lists = load_all() if lists is None else lists
    by_id = {d["id"]: d for d in m["docs"]}
    ids, used, stale = {}, [], []
    for x in lists:
        mine = [e for e in x["entries"] if e["split"] == m["name"]]
        for e in mine:
            d = by_id.get(e["id"])
            if d is None: stale.append(f"{x['name']}: {e['id']} is listed for {m['name']} but is not in its manifest")
            elif d["sha256"] != e["sha256"]: stale.append(f"{x['name']}: {e['id']} has changed since it was excluded (sha256 {d['sha256'][:12]}, list says {e['sha256'][:12]}); retire or re-review the list")
            elif e["id"] in ids: stale.append(f"{e['id']} is excluded by more than one list")
            else: ids[e["id"]] = dict(list=x["name"], reason=e["reason"], category=e["category"])
        if mine: used.append({k: x[k] for k in ("name", "decided_on", "decided_by", "scope", "rule", "why", "evidence", "product_finding", "retire_when", "not_covered")} | dict(path=x["_path"], n=len(mine)))
    if stale: raise ExclusionError("exclusion list does not match the documents, nothing was scored:\n  " + "\n  ".join(stale))
    by_cat = {}
    for v in ids.values(): by_cat[v["category"]] = by_cat.get(v["category"], 0) + 1
    return dict(split=m["name"], n=len(ids), of=len(m["docs"]), ids={k: ids[k]["reason"] for k in sorted(ids)}, by_category=dict(sorted(by_cat.items())), lists=used,
                applied="scoring and reporting only; documents, labels and manifests unchanged")


def without(m: dict, rows: list[dict], ids) -> tuple[dict, list[dict]]:
    """The manifest and result rows with the excluded documents removed. Rows for ids outside the manifest are kept, so they still surface as problems."""
    ids = set(ids)
    return dict(m, docs=[d for d in m["docs"] if d["id"] not in ids]), [r for r in rows if r.get("id") not in ids]


def legacy_view(report: dict, labels: dict, excluded_files) -> dict:
    """Split a pre-evalkit report (evals/report_*_v2.json: aggregate rates plus a complete list of per-document errors) into all / excluded views.
    Valid only because that report lists every wrong field per document and evaluated every document (not_evaluated must be empty)."""
    if report.get("not_evaluated"): raise ValueError("legacy report skipped documents; its per-document results cannot be reconstructed")
    docs = labels["docs"]; excluded_files = set(excluded_files)
    wrong = {}
    for e in report["errors"]:
        f, rest = e.split(": ", 1)
        many, one = re.match(r"wrong \[([^\]]*)\]", rest), re.match(r"wrong (\w+)", rest)          # two legacy formats: "wrong ['date', 'total']" and "wrong counterparty got=..."
        if many: names = re.findall(r"'(\w+)'", many[1])
        elif one: names = [one[1]]
        else: raise ValueError(f"unparsed legacy error line: {e!r}")
        wrong.setdefault(f, set()).update(names)
    def view(keep):
        out = {}
        for fld in ("doc_type", "date", "total", "counterparty"):
            scope = [d for d in keep if fld == "doc_type" or d["doc_type"] != "other"]     # the legacy scorer measured date/total/counterparty on business documents only
            ok = sum(fld not in wrong.get(d["file"], set()) for d in scope)
            out[fld] = dict(correct=ok, of=len(scope))
        out["documents"] = len(keep)
        if "issue_confusion" in report:                                                          # issue labels: only attributable per document when nothing is off the diagonal
            off = sum(n for k, n in report["issue_confusion"].items() if k.split("->")[0] != k.split("->")[1])
            out["issue"] = dict(correct=len(keep), of=len(keep)) if off == 0 else None
        return out
    allv = view(docs)
    for fld in ("doc_type", "date", "total", "counterparty"):                               # the split must reproduce the stored aggregate rates exactly
        if round(allv[fld]["correct"] / allv[fld]["of"], 3) != round(report["field_accuracy"][fld], 3): raise ValueError(f"legacy {fld} does not reproduce the stored rate")
    return dict(all=allv, excluding=view([d for d in docs if d["file"] not in excluded_files]), excluded=len(excluded_files & {d["file"] for d in docs}))
