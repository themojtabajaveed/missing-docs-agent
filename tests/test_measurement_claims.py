"""Measurement claims: every quoted figure names the manifest it was scored on, and no two manifests are compared.

Index: evals/m4/measurements.json, one row per recorded measurement.

  a. Every run under evals/m4/runs/ with a report.md has a row whose manifest_sha256 is the sha its report.md states. A run with no
     row, or a row that disagrees with the file it is read from (sha, manifest version or figure), fails. A row naming no run must say
     its run files are not in this repository.
  b. Every line of README.md, docs/**/*.md and the firm demo's measured lines that holds a figure NN/116 (or "NN of 116", the
     demo's wording) carries a manifest sha256 of at least eight hex characters, unless it sits inside a historical-record block.
  c. A line may name two manifests only when their label_values_sha256 are equal, or when it says "not compared".
  d. A line with "level with", "same as the baseline", "matches the baseline" or "holds" together with a figure fails unless it
     names two manifests and they are comparable by the same rule as c.
  Comparability is decided on label_values_sha256 and nothing else: the sha256 of the manifest with its review records stripped
  (REVIEW_RECORD_FIELDS). Every line the guard lets name two manifests is printed with its basis when the suite runs.
  test_label_values_* proves the rule both ways on the committed manifests and prints the computed values.
  e. A historical-record block carries a reason of at least 20 characters; an empty or short reason fails. Every exemption and its
     reason is printed when the suite runs.

A hex string counts as a manifest sha256 only if it is at least eight characters and the start of a dev_v1, heldout_v1 or
regression_v1 manifest file committed under data/eval/manifests/ or docs/manifest-history/; a commit hash does not count.

A historical-record block in Markdown:

    <!-- historical-record: why these lines are a record and not a claim, at least 20 characters -->
    ...
    <!-- /historical-record -->
"""

import hashlib
import json
import pathlib
import re
import subprocess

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


# The review records: who proposed or decided a label, when, and the log of those decisions. Nothing else is stripped.
REVIEW_RECORD_FIELDS = {"top": ("content_sha256", "label_changes"), "doc": ("review",)}


def label_values_sha256(manifest: dict) -> str:
    """sha256 of the manifest with its review records stripped: every file, label, flag, category and the set's own fields remain."""
    m = {k: v for k, v in manifest.items() if k not in REVIEW_RECORD_FIELDS["top"]}
    m["docs"] = [{k: v for k, v in d.items() if k not in REVIEW_RECORD_FIELDS["doc"]} for d in manifest["docs"]]
    return hashlib.sha256(json.dumps(m, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def manifest_files() -> dict[str, pathlib.Path]:
    """Every committed manifest file, by its content_sha256 (FROZEN.json is a list of hashes, not a manifest)."""
    out = {}
    for p in [*(ROOT / "data" / "eval" / "manifests").rglob("*.json"), *(ROOT / "docs" / "manifest-history").glob("*.json")]:
        j = json.loads(p.read_text())
        if isinstance(j.get("content_sha256"), str) and "docs" in j:
            out[j["content_sha256"]] = p
    return out


MANIFEST_FILES = manifest_files()
MANIFESTS = set(MANIFEST_FILES)
LABEL_VALUES = {sha: label_values_sha256(json.loads(p.read_text())) for sha, p in MANIFEST_FILES.items()}
FROZEN = json.loads((ROOT / "data" / "eval" / "manifests" / "FROZEN.json").read_text())["content_sha256"]


def manifests_on(line: str) -> set[str]:
    """The full manifest hashes a line names (each hex string of 8+ characters that starts one)."""
    return {m for h in HEX.findall(line) for m in MANIFESTS if m.startswith(h)}


def comparable(line: str):
    """(allowed, basis) for a line naming two or more manifests; basis says why, with the hashes."""
    ms = sorted(manifests_on(line))
    lv = {LABEL_VALUES[m] for m in ms}
    names = ", ".join(m[:16] for m in ms)
    if len(lv) == 1:
        return True, f"{names} share label values {next(iter(lv))[:16]}"
    if NOT_COMPARED in line.lower():
        return True, f'{names} have different label values ({", ".join(sorted(v[:16] for v in lv))}); the line says "not compared"'
    return False, f'{names} have different label values ({", ".join(sorted(v[:16] for v in lv))}) and the line does not say "not compared"'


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
        if m := OPEN.search(line):
            if opened_at:
                problems.append((i, "a historical-record block opens inside another"))
                blocks.append((opened_at, i - 1, reason))
            reason, opened_at = m.group(1).strip(), i
            continue
        if CLOSE.search(line):
            if not opened_at:
                problems.append((i, "a historical-record block closes without opening"))
            else:
                blocks.append((opened_at, i, reason))
            reason, opened_at = None, None
            continue
        lines.append((i, line, reason if opened_at else None))
    if opened_at:
        problems.append((opened_at, "a historical-record block never closes"))
        blocks.append((opened_at, i, reason))
    return lines, blocks, problems


def doc_lines():
    for p in markdown_files():
        lines, _, _ = parse_blocks(p)
        for i, line, reason in lines:
            yield f"{p.relative_to(ROOT)}:{i}", line, reason


def demo_lines():
    if not DEMO.exists():
        pytest.skip("the firm demonstration module is not on this branch (src/sample_run/firm_demo.py arrives with PR #73)")
    from sample_run import firm_demo as F

    for i, line in enumerate(DEMO.read_text().splitlines(), 1):
        yield f"{DEMO.relative_to(ROOT)}:{i}", line, None
    for i, line in enumerate(F.limits_lines(F.measured())):
        yield f"firm_demo.limits_lines()[{i}] as rendered", line, None


SOURCES = {"docs": doc_lines, "demo": demo_lines}


def fail(title: str, bad: list[str]):
    if bad:
        pytest.fail(f"{title} ({len(bad)}):\n" + "\n".join(bad), pytrace=False)


# ------------------------------------------------------------------ a. the index agrees with every run's own report
def index_rows() -> list[dict]:
    return json.loads(INDEX.read_text())["rows"]


def stated(read, source: str):
    """(manifest sha or its prefix, manifest version, numerator, denominator) as the run's own file states them; read(name) -> text."""
    if source == "report.json":
        md = read("report.md")
        sha = re.search(r"content sha256 `([0-9a-f]+)`", md).group(1)
        version = int(re.search(r"manifest v(\d+)", md).group(1))
        m = json.loads(read("report.json"))["metrics"]
    else:
        j = json.loads(read(source))
        sha, version, m = j["scored_against"]["content_sha256"], j["scored_against"]["manifest_version"], j["metrics"]
    return sha, version, m["all_fields"]["correct"], m["counts"]["expected_extract"]


def check_row(r: dict, read) -> list[str]:
    sha, version, k, n = stated(read, r["scored_from"])
    out, at = [], f"  {r['run_id']} ({r['scored_from']})"
    if not r["manifest_sha256"].startswith(sha):
        out.append(f"{at}: row says {r['manifest_sha256'][:16]}, the file says {sha[:16]}")
    if r["manifest_version"] != version:
        out.append(f"{at}: row says manifest v{r['manifest_version']}, the file says v{version}")
    if r["metric"] == "all_four_fields" and (r["numerator"], r["denominator"]) != (k, n):
        out.append(f"{at}: row says {r['numerator']}/{r['denominator']}, the file says {k}/{n}")
    return out


def git_has(commit: str) -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=ROOT, capture_output=True).returncode == 0


def test_a_every_run_has_a_row_that_agrees_with_its_report():
    rows, bad = index_rows(), []
    runs = sorted(d for d in RUNS.iterdir() if (d / "report.md").exists())
    for run in runs:
        mine = [r for r in rows if r["run_id"] == run.name]
        if not any(r["scored_from"] == "report.json" for r in mine):
            bad.append(f"  {run.relative_to(ROOT)}: no row in {INDEX.relative_to(ROOT)} read from its report.json")
        for r in mine:
            bad += check_row(r, lambda name, run=run: (run / name).read_text())
    names = {d.name for d in runs}
    for r in rows:
        at = f"  row {r['run_id']} ({r['prompt']})"
        if r["manifest_sha256"] not in MANIFESTS:
            bad.append(f"{at}: {r['manifest_sha256'][:16]} is not a committed manifest")
            continue
        if r.get("label_values_sha256") != LABEL_VALUES[r["manifest_sha256"]]:
            bad.append(
                f"{at}: label_values_sha256 {str(r.get('label_values_sha256'))[:16]} is not the value of its manifest, "
                f"{LABEL_VALUES[r['manifest_sha256']][:16]}"
            )
        if r["label_state"] not in ("proposed", "approved"):
            bad.append(f"{at}: label_state {r['label_state']!r}")
        if r["run_id"] not in names:
            f = r.get("files_on") or {}
            if not (f.get("branch") and f.get("commit") and f["branch"] in r["note"] and f["commit"][:7] in r["note"]):
                bad.append(
                    f"{at}: no such run under {RUNS.relative_to(ROOT)}; the row must name the branch and commit its files are on, in files_on and in its note"
                )
    assert runs, "no runs found"
    fail("Index rows missing or disagreeing with the runs' own reports", bad)


def test_a_rows_whose_files_are_on_another_branch_agree_with_that_commit():
    names = {d.name for d in RUNS.iterdir()}
    away = [r for r in index_rows() if r["run_id"] not in names]
    if not away:
        pytest.skip("every indexed run is on this branch")
    missing = [r["files_on"]["commit"] for r in away if not git_has(r["files_on"]["commit"])]
    if missing:
        pytest.skip(f"commit(s) {', '.join(c[:12] for c in missing)} not in this clone: fetch their branch to check those rows")
    bad = []
    for r in away:
        c, d = r["files_on"]["commit"], f"{RUNS.relative_to(ROOT)}/{r['run_id']}"
        read = lambda name, c=c, d=d: subprocess.run(["git", "show", f"{c}:{d}/{name}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        bad += check_row(r, read)
    fail("Index rows disagreeing with the commit their files are on", bad)


# ------------------------------------------------------------------ b, c, d over the docs and the demo's measured lines
@pytest.mark.parametrize("source", SOURCES)
def test_b_every_nn_of_116_figure_names_its_manifest(source):
    fail(
        "A figure NN/116 with no manifest sha256 on its line",
        [show(w, text) for w, text, reason in SOURCES[source]() if reason is None and FIGURE_116.search(text) and not manifests_on(text)],
    )


@pytest.mark.parametrize("source", SOURCES)
def test_c_two_manifests_on_a_line_only_when_comparable_or_not_compared(source, capsys):
    bad, ok = [], []
    for w, text, _ in SOURCES[source]():
        if len(manifests_on(text)) < 2:
            continue
        allowed, basis = comparable(text)
        (ok if allowed else bad).append(f"{show(w, text)}\n      basis: {basis}")
    with capsys.disabled():
        print(f"\nLines permitted to name two manifests, {source} ({len(ok)}):", *(ok or ["  none"]), sep="\n")
    fail("Two manifests on one line, neither comparable nor marked not compared", bad)


@pytest.mark.parametrize("source", SOURCES)
def test_d_level_with_and_its_kin_need_two_comparable_manifests(source, capsys):
    bad, ok = [], []
    for w, text, _ in SOURCES[source]():
        if not (LEVEL.search(text) and ANY_FIGURE.search(text)):
            continue
        if len(manifests_on(text)) < 2:
            bad.append(f"{show(w, text)}\n      basis: names fewer than two manifests")
            continue
        allowed, basis = comparable(text)
        (ok if allowed else bad).append(f"{show(w, text)}\n      basis: {basis}")
    with capsys.disabled():
        print(f"\nLines permitted to say level with / same as / matches / holds, {source} ({len(ok)}):", *(ok or ["  none"]), sep="\n")
    fail('"level with", "same as the baseline", "matches the baseline" or "holds" beside a figure, without two comparable manifests', bad)


# ------------------------------------------------------------------ the rule, proved both ways on the committed manifests
PROOF = {
    "c41b0f64c7f8e3a3": "dev_v1 v3, labels proposed (v4.1, v4.2)",
    "7ab7831761d04d98": "dev_v1 v3, approval recorded (v4.3, v3 like-for-like)",
    "e9beb6653b1c3143": "dev_v1 v3, decided_by rewritten (current)",
    "7a159017f7ddee2c": "dev_v1 v1 (October, as stored)",
    "d536dfea97925c08": "dev_v1 v2 (October, rescored)",
}


def lv(prefix: str) -> str:
    [sha] = [m for m in MANIFESTS if m.startswith(prefix)]
    return LABEL_VALUES[sha]


def test_label_values_prove_the_rule_both_ways(capsys):
    with capsys.disabled():
        print(
            "\nlabel_values_sha256, computed now from the committed manifests (review records stripped: "
            f"{', '.join(REVIEW_RECORD_FIELDS['top'])} at the top, {', '.join(REVIEW_RECORD_FIELDS['doc'])} on each document):"
        )
        for p, what in PROOF.items():
            print(f"  manifest {p} -> label values {lv(p)}   {what}")
    if lv("c41b0f64c7f8e3a3") != lv("7ab7831761d04d98"):
        pytest.fail(
            "STOP: stripping the review records from c41b0f64 and 7ab78317 does not give identical label values, so the approval "
            "changed more than the review records and v4.1/v4.2 are not comparable with v4.3. No fallback.",
            pytrace=False,
        )
    assert lv("7ab7831761d04d98") == lv("e9beb6653b1c3143"), "the decided_by rewrite changed more than the review records"
    october = {lv("7a159017f7ddee2c"), lv("d536dfea97925c08")}
    assert len(october) == 2, "October v1 and v2 should differ: the dev-111 and dev-113 labels changed"
    assert lv("c41b0f64c7f8e3a3") not in october, "the rewritten manifest must not share label values with either October manifest"


def test_label_values_see_a_label_change_and_ignore_a_review_change():
    m = json.loads(MANIFEST_FILES[next(s for s in MANIFESTS if s.startswith("7ab7831761d04d98"))].read_text())
    base = label_values_sha256(m)
    reviewed = json.loads(json.dumps(m))
    reviewed["docs"][0]["review"] = {"status": "anything"}
    reviewed["label_changes"] = []
    relabelled = json.loads(json.dumps(m))
    relabelled["docs"][0]["labels"]["total"] = 0.01
    refiled = json.loads(json.dumps(m))
    refiled["docs"][0]["sha256"] = "0" * 64
    assert label_values_sha256(reviewed) == base
    assert label_values_sha256(relabelled) != base and label_values_sha256(refiled) != base


def test_every_frozen_hash_is_a_committed_manifest():
    assert set(FROZEN.values()) <= MANIFESTS, "FROZEN.json pins a hash with no committed manifest file"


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
