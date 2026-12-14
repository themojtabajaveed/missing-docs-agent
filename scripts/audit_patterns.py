"""Planted-mutation patterns kept as data (scripts/audit_patterns.json), for the negative checks in scripts/*_audit.py.

A negative check plants a defect by replacing exact source text, so a pattern breaks whenever its target is reformatted. The patterns that the
move to ruff format would have broken live in audit_patterns.json instead of in the audit scripts, generated rather than retyped:

  python scripts/audit_patterns.py generate --base REF     rewrite audit_patterns.json from the patterns the audits held at REF
  python scripts/audit_patterns.py check                   every pattern in audit_patterns.json occurs exactly once in its target

generate takes each mutation the audits defined at REF (86eccae: main before the format stage) and keeps it only if formatting its target
breaks it. If the target is still the text it was at REF, the pattern is stored as REF's text; if the target is now REF's text as ruff formats
it, the pattern is the formatted target and the formatted mutant (REF's mutant, run through ruff format) where they differ, widened by whole
lines until the old text is unique. A target changed in any other way is refused: regenerate by hand only after reading why.

An audit loads its patterns with P = audit_patterns.patterns(__file__), then M(*P(name, file), tests, expect): P returns the name, the file
(checked against the data) and the old and new text, a str for a single replacement and a list for several applied in turn."""

import argparse
import difflib
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path(__file__).with_name("audit_patterns.json")


def patterns(audit_file):
    table = json.loads(DATA.read_text(encoding="utf-8"))[pathlib.Path(audit_file).name]

    def P(name, file):
        entry = table[name]
        if entry["file"] != file:
            raise ValueError(f"{name}: audit_patterns.json has it in {entry['file']}, the audit in {file}")
        return name, file, entry["old"], entry["new"]

    return P


def _apply(text, olds, news):
    for o, n in zip(olds, news, strict=True):
        text = text.replace(o, n)
    return text


def _ruff_format(text, name):
    r = subprocess.run([sys.executable, "-m", "ruff", "format", "--no-cache", "--stdin-filename", name, "-"], input=text, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"ruff format {name}: {r.stderr.strip()}")
    return r.stdout


_DUMP = r"""
import io, json, pathlib, runpy, sys, contextlib
root, audit = pathlib.Path(sys.argv[1]), sys.argv[2]
sys.path[:0] = [str(root / "scripts"), str(root / "src"), str(root / "tests")]
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(str(root / "scripts" / audit), run_name="patterns")
out = []
for v in g.values():
    if isinstance(v, (list, tuple)) and v and all(isinstance(x, dict) and "old" in x and "file" in x for x in v):
        out += [{"name": m["name"], "file": m["file"], "old": m["old"], "new": m["new"]} for m in v]
print(json.dumps(out))
"""


def _mutations(tree):
    found = {}
    for audit in sorted(p.name for p in (tree / "scripts").glob("*_audit.py")):
        r = subprocess.run([sys.executable, "-c", _DUMP, str(tree), audit], cwd=tree, capture_output=True, text=True, check=True)
        muts = {}
        for m in json.loads(r.stdout):
            if m["name"] in muts and muts[m["name"]] != m:
                raise ValueError(f"{audit}: two different mutations named {m['name']!r}")
            muts[m["name"]] = m
        found[audit] = muts
    return found


def _widened(before, after):
    """The line hunks where before and after differ, each widened by whole lines until its old text occurs once in before."""
    lb, la = before.splitlines(keepends=True), after.splitlines(keepends=True)
    hunks = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, lb, la, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        lo, hi = i1, i2
        while True:
            old = "".join(lb[lo:hi])
            if old and before.count(old) == 1:
                break
            if lo == 0 and hi == len(lb):
                raise ValueError("no unique context")
            lo, hi = max(lo - 1, 0), min(hi + 1, len(lb))
        hunks.append((lo, hi, i1, i2, j1, j2))
    return lb, la, hunks


def _generated(target, mutant, as_list):
    lb, la, hunks = _widened(target, mutant)
    if not as_list and len(hunks) > 1:  # one replacement: one block from the first change to the last
        lo, hi = min(h[0] for h in hunks), max(h[1] for h in hunks)
        i1, i2, j1, j2 = hunks[0][2], hunks[-1][3], hunks[0][4], hunks[-1][5]
        hunks = [(lo, hi, i1, i2, j1, j2)]
    olds, news = [], []
    for lo, hi, i1, i2, j1, j2 in hunks:
        olds.append("".join(lb[lo:hi]))
        news.append("".join(lb[lo:i1]) + "".join(la[j1:j2]) + "".join(lb[i2:hi]))
    if _apply(target, olds, news) != mutant or any(target.count(o) != 1 for o in olds):
        raise ValueError("generated pattern does not reproduce the mutant")
    return (olds, news) if as_list else (olds[0], news[0])


def generate(base):
    with tempfile.TemporaryDirectory() as tmp:
        tree = pathlib.Path(tmp)
        archive = subprocess.run(["git", "archive", base], cwd=ROOT, capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(tree)], input=archive, check=True)
        found = _mutations(tree)
        table, formatted = {}, {}
        for audit, muts in found.items():
            for name, m in sorted(muts.items()):
                if not m["file"].endswith(".py"):
                    continue
                as_list = isinstance(m["old"], list)
                olds, news = (m["old"], m["new"]) if as_list else ([m["old"]], [m["new"]])
                was = (tree / m["file"]).read_text(encoding="utf-8")
                if m["file"] not in formatted:
                    formatted[m["file"]] = _ruff_format(was, m["file"])
                if all(formatted[m["file"]].count(o) == was.count(o) for o in olds):
                    continue  # formatting leaves this pattern working: it stays in its audit
                now = (ROOT / m["file"]).read_text(encoding="utf-8")
                if now == was:
                    old, new = m["old"], m["new"]
                elif now == formatted[m["file"]]:
                    old, new = _generated(now, _ruff_format(_apply(was, olds, news), m["file"]), as_list)
                else:
                    raise ValueError(f"{audit}: {name}: {m['file']} has changed beyond formatting since {base}")
                table.setdefault(audit, {})[name] = {"file": m["file"], "old": old, "new": new}
    DATA.write_text(json.dumps(table, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{DATA.relative_to(ROOT)}: {sum(len(v) for v in table.values())} mutations from {len(table)} audits")


def check():
    table, bad, n = json.loads(DATA.read_text(encoding="utf-8")), [], 0
    for audit, muts in sorted(table.items()):
        for name, e in sorted(muts.items()):
            text = (ROOT / e["file"]).read_text(encoding="utf-8")
            for o in e["old"] if isinstance(e["old"], list) else [e["old"]]:
                n += 1
                if text.count(o) != 1:
                    bad.append(f"{audit}: {name}: occurs {text.count(o)} times in {e['file']}")
    print(f"{n} patterns, {len(bad)} not found exactly once", *bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("generate").add_argument("--base", required=True)
    sub.add_parser("check")
    a = ap.parse_args()
    sys.exit(generate(a.base) if a.cmd == "generate" else check())
