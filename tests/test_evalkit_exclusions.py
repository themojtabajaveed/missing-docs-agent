"""Documented scoring exclusions (data/eval/exclusions/): bound to exact bytes, applied only at scoring and reporting time, never hidden.
Every score is printed twice (raw on all documents, and with the list removed); a stale list refuses before any provider call.
Offline: no network, no keys. heldout_v1 is never opened here. Run: make eval-metrics-test"""
import copy, json, pathlib, re, sys
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import evalkit_support as S
from evalkit import exclusions, manifest, metrics, report, runner
from evalkit.oracle import Oracle
import providers

ROOT = runner.ROOT
LIST = ROOT / "data/eval/exclusions/sales_invoice_issuer_v1.json"
DEV, REG = (ROOT / f"data/eval/manifests/{n}.json" for n in ("dev_v1", "regression_v1"))
RUNS = sorted(p.parent for p in ROOT.glob("evals/m*/runs/*/exclusion_view_sales_invoice_issuer_v1.json"))


def test_the_committed_list_names_exactly_the_61_sales_invoices_with_a_one_line_reason_and_a_date():
    x = json.loads(LIST.read_text())
    assert exclusions.problems(x) == [] and x["decided_on"] == "2026-12-09"
    for split, path, n in (("dev_v1", DEV, 42), ("regression_v1", REG, 19)):
        m = manifest.load(path); sales = {d["id"] for d in m["docs"] if (d.get("labels") or {}).get("doc_type") == "sales_invoice"}
        mine = [e for e in x["entries"] if e["split"] == split]
        assert len(mine) == n and {e["id"] for e in mine} == sales, split
    assert all(e["reason"].startswith("Prints 'Customer: ") and "\n" not in e["reason"] for e in x["entries"])
    assert "no issuer field" in x["product_finding"] and "scoring and reporting only" in x["scope"]


def test_the_list_binds_to_the_committed_bytes_and_changes_no_document_label_or_manifest():
    for path, n in ((DEV, 42), (REG, 19)):
        m = manifest.load(path); before = copy.deepcopy(m)
        e = exclusions.applicable(m)
        assert e["n"] == n and m == before                                     # applying it mutates nothing
        assert manifest.validate(m) == []                                     # hashes, sizes and labels still check out
        for d in m["docs"]:                                                     # every listed file still exists, byte for byte as the list says
            if d["id"] in e["ids"]: assert manifest.sha256_bytes((ROOT / d["path"]).read_bytes()) == d["sha256"]


def test_a_changed_or_missing_listed_document_makes_scoring_refuse():
    m = manifest.load(DEV)
    changed = copy.deepcopy(m); changed["docs"][0]["sha256"] = "0" * 64           # dev-001 rewritten (as v4.1 will do)
    with pytest.raises(exclusions.ExclusionError, match="has changed since it was excluded"): exclusions.applicable(changed)
    missing = copy.deepcopy(m); missing["docs"] = [d for d in m["docs"] if d["id"] != "dev-001"]
    with pytest.raises(exclusions.ExclusionError, match="not in its manifest"): exclusions.applicable(missing)


def test_malformed_lists_are_refused(tmp_path):
    good = json.loads(LIST.read_text())
    for mutate, msg in ((lambda x: x.pop("decided_on"), "lacks 'decided_on'"), (lambda x: x["entries"][0].update(reason="two\nlines"), "one line"),
                        (lambda x: x["entries"].append(dict(x["entries"][0])), "listed twice"), (lambda x: x.update(decided_on="soon"), "not a date")):
        x = copy.deepcopy(good); mutate(x); (tmp_path / "sales_invoice_issuer_v1.json").write_text(json.dumps(x))
        with pytest.raises(exclusions.ExclusionError, match=re.escape(msg)): exclusions.load_all(tmp_path)


def test_raw_view_is_the_unchanged_scorer_and_the_excluded_view_is_the_same_scorer_on_the_rest(tmp_path):
    m = manifest.load(REG); e = exclusions.applicable(m)
    rows = [runner.run_one(d, Oracle(m), ROOT) for d in m["docs"]]
    raw, kept = metrics.score_views(m, rows, e, 0.6)
    assert raw == metrics.score(m, rows, 0.6)
    m2, rows2 = exclusions.without(m, rows, e["ids"])
    assert kept == metrics.score(m2, rows2, 0.6) and kept["counts"]["manifest_total"] == 53 - 19 and len(m["docs"]) == 53


def test_a_run_prints_every_score_twice_and_names_the_exclusion_in_the_report_and_its_limits(tmp_path):
    m = manifest.load(REG)
    rep = runner.run(m, str(REG), providers.RegexBaseline(), "regex_baseline", "offline_baseline_not_ai", "rx", out_dir=tmp_path / "runs", tau=0.6, tau_source="t", ledger_path=tmp_path / "l.json")
    assert rep["exclusion"]["n"] == 19 and rep["metrics"]["counts"]["manifest_total"] == 53 and rep["metrics_excluded"]["counts"]["manifest_total"] == 34
    md = (tmp_path / "runs" / "rx" / "report.md").read_text()
    raw_v, ex_v = "all 53 documents (raw)", "excluding 19 (34 left)"
    for f in ("doc_type", "date", "total", "counterparty", "counterparty_as_printed"):
        assert re.search(rf"^\| {f} \| {re.escape(raw_v)} \|", md, re.M) and re.search(rf"^\| {f} \| {re.escape(ex_v)} \|", md, re.M), f
    for line in ("All four fields correct, ", "real problem called fine", "silent errors", "manifest total"):
        assert md.count(line) >= 2, line                                       # once per view
    assert "## Exclusion (applied at scoring and reporting time only)" in md and "decided 2026-12-09" in md and "`reg-doc01_sales_invoice_clean`" in md
    lim = md.split("## Limits of this report", 1)[1]
    assert "**Exclusion:** 19 documents" in lim and "The product has no issuer field" in lim
    assert "**[excluded]**" in md                                              # error lists mark excluded ids instead of dropping them
    ok, msg = runner.rescore(tmp_path / "runs" / "rx"); assert ok and "both views" in msg, msg
    stored = json.loads((tmp_path / "runs" / "rx" / "report.json").read_text()); stored["metrics_excluded"]["all_fields"]["correct"] += 1
    (tmp_path / "runs" / "rx" / "report.json").write_text(json.dumps(stored))
    ok, msg = runner.rescore(tmp_path / "runs" / "rx"); assert not ok and "metrics_excluded" in msg


def test_a_stale_list_refuses_the_run_before_any_provider_call(tmp_path, monkeypatch):
    m = manifest.load(REG); lst = exclusions.load_all()
    bad = copy.deepcopy(lst); next(e for e in bad[0]["entries"] if e["split"] == "regression_v1")["sha256"] = "f" * 64
    monkeypatch.setattr(exclusions, "load_all", lambda d=None: bad)
    prov = S.Scripted(lambda *a: "{}")
    with pytest.raises(SystemExit, match="exclusion list does not match"):
        runner.run(m, str(REG), prov, "scripted", "harness_selftest_oracle", "st", out_dir=tmp_path / "runs", tau=0.6, tau_source="t", ledger_path=tmp_path / "l.json")
    assert prov.calls == [] and not (tmp_path / "runs" / "st").exists()


def test_a_set_with_no_list_says_so_instead_of_staying_silent(tmp_path):
    m = S.mini_manifest(tmp_path)
    rep = runner.run(m, "mini.json", Oracle(m), "oracle", "harness_selftest_oracle", "mm", out_dir=tmp_path / "runs", root=tmp_path, tau=0.6, tau_source="t", ledger_path=tmp_path / "l.json")
    assert rep["exclusion"]["n"] == 0 and rep["metrics_excluded"] == rep["metrics"]
    assert "Nothing is excluded for `mini_dev`" in (tmp_path / "runs" / "mm" / "report.md").read_text()


@pytest.mark.parametrize("run_dir", RUNS, ids=[p.name for p in RUNS])
def test_committed_exclusion_views_reproduce_and_leave_the_run_report_alone(run_dir, tmp_path):
    ok, msg = runner.rescore(run_dir); assert ok, msg                         # report.json still matches its raw replies exactly
    stored = json.loads((run_dir / "exclusion_view_sales_invoice_issuer_v1.json").read_text())
    work = tmp_path / run_dir.name; work.mkdir()
    for f in ("run.json", "raw.jsonl", "report.json"): (work / f).write_bytes((run_dir / f).read_bytes())
    runner.exclusion_view(work, today=__import__("datetime").date.fromisoformat(stored["addendum"]["made_on"]))
    assert (work / "exclusion_view_sales_invoice_issuer_v1.json").read_text() == (run_dir / "exclusion_view_sales_invoice_issuer_v1.json").read_text()
    assert (work / "exclusion_view_sales_invoice_issuer_v1.md").read_text() == (run_dir / "exclusion_view_sales_invoice_issuer_v1.md").read_text()
    assert (work / "report.json").read_bytes() == (run_dir / "report.json").read_bytes()


def test_every_dev_and_regression_run_has_its_excluded_view():
    runs = sorted(p.parent for p in ROOT.glob("evals/m*/runs/*/raw.jsonl") if json.loads((p.parent / "run.json").read_text())["dataset"]["name"] in ("dev_v1", "regression_v1"))
    assert runs and runs == RUNS


def test_legacy_readme_figures_split_exactly_and_unsplittable_reports_are_refused():
    files = [pathlib.Path(e["path"]).name for e in json.loads(LIST.read_text())["entries"] if e["split"] == "regression_v1"]
    labels = json.loads((ROOT / "data/evalset/labels.json").read_text())
    g = exclusions.legacy_view(json.loads((ROOT / "evals/report_evalset_text_gemini_v2.json").read_text()), labels, files)
    pair = lambda v: {k: (v[k]["correct"], v[k]["of"]) for k in ("doc_type", "date", "total", "counterparty", "issue")}
    assert pair(g["all"]) == dict(doc_type=(53, 53), date=(49, 49), total=(49, 49), counterparty=(46, 49), issue=(53, 53))
    assert pair(g["excluding"]) == dict(doc_type=(34, 34), date=(30, 30), total=(30, 30), counterparty=(30, 30), issue=(34, 34))
    r = exclusions.legacy_view(json.loads((ROOT / "evals/report_evalset_text_regex_baseline_v2.json").read_text()), labels, files)["excluding"]
    assert (r["doc_type"]["correct"], r["date"]["correct"], r["counterparty"]["correct"]) == (22, 17, 23)
    with pytest.raises(ValueError, match="does not reproduce"):
        exclusions.legacy_view(json.loads((ROOT / "evals/report_evalset_text_groq_v2.json").read_text()), labels, files)


def test_readme_states_the_exclusion_and_the_missing_issuer_field_in_known_limitations():
    readme = (ROOT / "README.md").read_text()
    lim = readme.split("## Known limitations", 1)[1].split("\n## ", 1)[0]
    assert "**Scoring exclusion (decided 9 Dec 2026, owner decision C).**" in lim and "sales_invoice_issuer_v1" in lim and "every score is printed twice" in lim
    assert "**The product has no issuer field, so it cannot distinguish a document the client issued from one addressed to the client.**" in lim
    quoted = [l for l in readme.splitlines() if "46/49" in l]                              # every line quoting the legacy score also carries its excluded view
    assert len(quoted) == 3 and all("30/30" in l and "sales_invoice_issuer_v1" in l for l in quoted)
