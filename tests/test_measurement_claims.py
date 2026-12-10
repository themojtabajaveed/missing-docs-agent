"""Measurement claims: every quoted figure names the manifest it was scored on, and no two manifests are compared.

Index: evals/m4/measurements.json, one row per recorded measurement.

  a. Every run under evals/m4/runs/ with a report.md has a row whose manifest_sha256 is the sha its report.md states. A run with no
     row, or a row that disagrees with the file it is read from (sha, manifest version or figure), fails. A row naming no run must say
     its run files are not in this repository.
  b. Every line of README.md, docs/**/*.md and the firm demo's measured lines that holds a figure NN/116 (or "NN of 116", the
     demo's wording) carries a manifest sha256 of at least eight hex characters, unless it sits inside a historical-record block.
  c. No line carries two different manifest sha256 values unless it also says "not compared".
  d. A line with "level with", "same as the baseline", "matches the baseline" or "holds" together with a figure fails unless it
     carries two different manifest sha256 values and "not compared".
  e. A historical-record block carries a reason of at least 20 characters; an empty or short reason fails. Every exemption and its
     reason is printed when the suite runs.

A hex string counts as a manifest sha256 only if it is at least eight characters and the start of a dev_v1, heldout_v1 or
regression_v1 manifest hash committed under data/eval/manifests/ or docs/manifest-history/; a commit hash does not count.

A historical-record block in Markdown:

    <!-- historical-record: why these lines are a record and not a claim, at least 20 characters -->
    ...
    <!-- /historical-record -->
"""
import json, pathlib, re
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = ROOT / "evals" / "m4" / "measurements.json"
RUNS = ROOT / "evals" / "m4" / "runs"
DEMO = ROOT / "src" / "sample_run" / "firm_demo.py"
MIN_REASON = 20

FIGURE_116 = re.compile(r"(?<![\w./])\d{1,3}(?:\s*/\s*|\s+of\s+)116(?!\d)")
ANY_FIGURE = re.compile(r"\d+(?:\.\d+)?\s*%|\d+\s*/\s*\d+|\d+\s+of\s+\d+")
HEX = re.compile(r"(?<![0-9a-f])[0-9a-f]{8,64}(?![0-9a-f])")
LEVEL = re.compile(r"level with|same as the baseline|matches the baseline|\bholds\b", re.I)
OPEN = re.compile(r"<!--\s*historical-record\b:?(.*?)-->")
CLOSE = re.compile(r"<!--\s*/historical-record\s*-->")
NOT_COMPARED = "not compared"


def known_manifests() -> set[str]:
    out = set()
    for p in [*(ROOT / "data" / "eval" / "manifests").rglob("*.json"), *(ROOT / "docs" / "manifest-history").glob("*.json")]:
        sha = json.loads(p.read_text()).get("content_sha256")
        out |= {sha} if isinstance(sha, str) else set((sha or {}).values())   # FROZEN.json maps each set to its hash
    return out


MANIFESTS = known_manifests()


def manifests_on(line: str) -> set[str]:
    """The full manifest hashes a line names (each hex string of 8+ characters that starts one)."""
    return {m for h in HEX.findall(line) for m in MANIFESTS if m.startswith(h)}


def show(where: str, line: str) -> str:
    line = line.strip()
    return f"  {where}: {line if len(line) <= 240 else line[:237] + '...'}"


# ------------------------------------------------------------------ the lines checked, with their exemptions
def markdown_files() -> list[pathlib.Path]:
    return [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]


def parse_blocks(path: pathlib.Path):
    """(lines, blocks, problems): each line as (number, text, reason of the historical-record block it sits in, or None); each block
    as (first line, last line, reason); and any malformed block."""
    lines, blocks, reason, opened_at, problems = [], [], None, None, []
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if (m := OPEN.search(line)):
            if opened_at: problems.append((i, "a historical-record block opens inside another")); blocks.append((opened_at, i - 1, reason))
            reason, opened_at = m.group(1).strip(), i
            continue
        if CLOSE.search(line):
            if not opened_at: problems.append((i, "a historical-record block closes without opening"))
            else: blocks.append((opened_at, i, reason))
            reason, opened_at = None, None
            continue
        lines.append((i, line, reason if opened_at else None))
    if opened_at: problems.append((opened_at, "a historical-record block never closes")); blocks.append((opened_at, i, reason))
    return lines, blocks, problems


def doc_lines():
    for p in markdown_files():
        lines, _, _ = parse_blocks(p)
        for i, line, reason in lines: yield f"{p.relative_to(ROOT)}:{i}", line, reason


def demo_lines():
    if not DEMO.exists(): pytest.skip("the firm demonstration module is not on this branch (src/sample_run/firm_demo.py arrives with PR #73)")
    from sample_run import firm_demo as F
    for i, line in enumerate(DEMO.read_text().splitlines(), 1): yield f"{DEMO.relative_to(ROOT)}:{i}", line, None
    for i, line in enumerate(F.limits_lines(F.measured())): yield f"firm_demo.limits_lines()[{i}] as rendered", line, None


SOURCES = {"docs": doc_lines, "demo": demo_lines}


def fail(title: str, bad: list[str]):
    if bad: pytest.fail(f"{title} ({len(bad)}):\n" + "\n".join(bad), pytrace=False)


# ------------------------------------------------------------------ a. the index agrees with every run's own report
def index_rows() -> list[dict]:
    return json.loads(INDEX.read_text())["rows"]


def stated(run: pathlib.Path, source: str):
    """(manifest sha or its prefix, manifest version, numerator, denominator) as the run's own file states them."""
    if source == "report.json":
        md = (run / "report.md").read_text()
        sha = re.search(r"content sha256 `([0-9a-f]+)`", md).group(1)
        version = int(re.search(r"manifest v(\d+)", md).group(1))
        m = json.loads((run / "report.json").read_text())["metrics"]
    else:
        j = json.loads((run / source).read_text())
        sha, version, m = j["scored_against"]["content_sha256"], j["scored_against"]["manifest_version"], j["metrics"]
    return sha, version, m["all_fields"]["correct"], m["counts"]["expected_extract"]


def test_a_every_run_has_a_row_that_agrees_with_its_report():
    rows, bad = index_rows(), []
    runs = sorted(d for d in RUNS.iterdir() if (d / "report.md").exists())
    for run in runs:
        mine = [r for r in rows if r["run_id"] == run.name]
        if not any(r["scored_from"] == "report.json" for r in mine):
            bad.append(f"  {run.relative_to(ROOT)}: no row in {INDEX.relative_to(ROOT)} read from its report.json")
        for r in mine:
            sha, version, k, n = stated(run, r["scored_from"])
            if not r["manifest_sha256"].startswith(sha):
                bad.append(f"  {run.name} ({r['scored_from']}): row says {r['manifest_sha256'][:16]}, the file says {sha[:16]}")
            if r["manifest_version"] != version:
                bad.append(f"  {run.name} ({r['scored_from']}): row says manifest v{r['manifest_version']}, the file says v{version}")
            if r["metric"] == "all_four_fields" and (r["numerator"], r["denominator"]) != (k, n):
                bad.append(f"  {run.name} ({r['scored_from']}): row says {r['numerator']}/{r['denominator']}, the file says {k}/{n}")
    names = {d.name for d in runs}
    for r in rows:
        if r["manifest_sha256"] not in MANIFESTS: bad.append(f"  row {r['run_id']}: {r['manifest_sha256'][:16]} is not a committed manifest")
        if r["label_state"] not in ("proposed", "approved"): bad.append(f"  row {r['run_id']}: label_state {r['label_state']!r}")
        if r["run_id"] is None:
            if r["scored_from"] is not None or "not in this repository" not in r["note"]:
                bad.append(f"  row for prompt {r['prompt']} names no run: it must say its run files are not in this repository")
        elif r["run_id"] not in names: bad.append(f"  row {r['run_id']}: no such run under {RUNS.relative_to(ROOT)} with a report.md")
    assert runs, "no runs found"
    fail("Index rows missing or disagreeing with the runs' own reports", bad)


# ------------------------------------------------------------------ b, c, d over the docs and the demo's measured lines
@pytest.mark.parametrize("source", SOURCES)
def test_b_every_nn_of_116_figure_names_its_manifest(source):
    fail("A figure NN/116 with no manifest sha256 on its line",
         [show(w, l) for w, l, reason in SOURCES[source]() if reason is None and FIGURE_116.search(l) and not manifests_on(l)])


@pytest.mark.parametrize("source", SOURCES)
def test_c_no_line_puts_two_manifests_together_unless_not_compared(source):
    fail(f'Two different manifest sha256 values on one line without "{NOT_COMPARED}"',
         [show(w, l) for w, l, _ in SOURCES[source]() if len(manifests_on(l)) >= 2 and NOT_COMPARED not in l.lower()])


@pytest.mark.parametrize("source", SOURCES)
def test_d_level_with_and_its_kin_need_two_manifests_and_not_compared(source):
    fail('"level with", "same as the baseline", "matches the baseline" or "holds" beside a figure, without two manifests and "not compared"',
         [show(w, l) for w, l, _ in SOURCES[source]()
          if LEVEL.search(l) and ANY_FIGURE.search(l) and not (len(manifests_on(l)) >= 2 and NOT_COMPARED in l.lower())])


# ------------------------------------------------------------------ e. the escape hatch carries its reason
def test_e_every_historical_record_block_carries_a_reason(capsys):
    shown, bad = [], []
    for p in markdown_files():
        _, blocks, problems = parse_blocks(p)
        bad += [f"  {p.relative_to(ROOT)}:{i}: {why}" for i, why in problems]
        for first, last, reason in blocks:
            shown.append(f"  {p.relative_to(ROOT)}:{first}-{last}: {reason or '(no reason)'}")
            if len(reason) < MIN_REASON:
                bad.append(f"  {p.relative_to(ROOT)}:{first}: reason {reason!r} is shorter than {MIN_REASON} characters")
    with capsys.disabled():
        print(f"\nHistorical-record exemptions ({len(shown)}):", *(shown or ["  none"]), sep="\n")
    fail("Historical-record blocks without a usable reason", bad)
