"""The CI quality gate: lint (ruff), format (ruff format), types (mypy) and security (bandit), each held to a committed baseline that may only shrink.

  python scripts/ci_quality_gate.py lint|format|types|security     check: fail on any finding not in the baseline, or a baseline entry gone
  python scripts/ci_quality_gate.py lint|format|types|security --update     rewrite that baseline from the current findings (review the diff)

Why a baseline and not a clean sweep: the codebase predates these tools, and the milestone negative checks (scripts/m*_audit.py) plant defects
by matching exact source text. Reformatting or mechanically "fixing" ~1,300 existing findings would silently break hundreds of those patterns,
so the existing findings are recorded instead, and everything new is held to the full rules:
  - a new finding anywhere fails the run, and so does any finding in a new file;
  - a baseline entry that no longer occurs also fails the run, so a fix must remove its entry (python ... --update) and the baseline only
    shrinks; an entry cannot outlive the code it excused.
An entry is the file, the rule and the finding's source line (or message), never a line number, so an edit elsewhere in a file does not
disturb it, and a duplicate is counted, so a second copy of an excused finding is new. The rules themselves live in pyproject.toml."""

import argparse
import collections
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = ROOT / "ci" / "baselines"
PATHS = ("src", "scripts", "tests")


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def source_line(path: str, row: int) -> str:
    try:
        return (ROOT / path).read_text(encoding="utf-8").splitlines()[row - 1].strip()
    except (OSError, IndexError, UnicodeDecodeError):
        return ""


def lint() -> list[str]:
    r = run([sys.executable, "-m", "ruff", "check", "--output-format", "json", "--no-cache", *PATHS])
    if r.returncode not in (0, 1):
        sys.exit(f"ruff failed to run ({r.returncode}):\n{r.stderr}")
    out = []
    for f in json.loads(r.stdout or "[]"):
        path = pathlib.Path(f["filename"]).resolve().relative_to(ROOT).as_posix()
        out.append(f"{path} | {f['code']} | {source_line(path, f['location']['row'])}")
    return out


def fmt() -> list[str]:
    r = run([sys.executable, "-m", "ruff", "format", "--check", "--no-cache", "--output-format", "json", *PATHS])
    if r.returncode not in (0, 1):
        sys.exit(f"ruff format failed to run ({r.returncode}):\n{r.stderr}")
    return sorted({pathlib.Path(f["filename"]).resolve().relative_to(ROOT).as_posix() for f in json.loads(r.stdout or "[]")})


def types() -> list[str]:
    r = run([sys.executable, "-m", "mypy", "src"])
    if r.returncode not in (0, 1) or ("error: " not in r.stdout and r.returncode == 1):
        sys.exit(f"mypy failed to run ({r.returncode}):\n{r.stdout}{r.stderr}")
    out = []
    for line in r.stdout.splitlines():
        m = re.match(r"^(.+?):(\d+): error: (.+?)(?:  \[([a-z-]+)\])?$", line)
        if m:
            out.append(f"{m.group(1)} | {m.group(4) or 'error'} | {m.group(3)}")
    return out


def security() -> list[str]:
    # bandit at medium severity and medium confidence or above; its findings were reviewed before they were first recorded (see ci/README.md)
    r = run([sys.executable, "-m", "bandit", "-c", "pyproject.toml", "-r", "src", "scripts", "-ll", "-ii", "-q", "-f", "json"])
    if r.returncode not in (0, 1):
        sys.exit(f"bandit failed to run ({r.returncode}):\n{r.stderr}")
    out = []
    for f in json.loads(r.stdout or "{}").get("results", []):
        path = pathlib.Path(f["filename"]).resolve().relative_to(ROOT).as_posix()
        out.append(f"{path} | {f['test_id']} | {source_line(path, f['line_number'])}")
    return out


CHECKS = {"lint": lint, "format": fmt, "types": types, "security": security}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("check", choices=CHECKS)
    ap.add_argument("--update", action="store_true")
    a = ap.parse_args()
    found = sorted(CHECKS[a.check]())
    path = BASE / f"{a.check}.txt"
    if a.update:
        BASE.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{x}\n" for x in found))
        print(f"{a.check}: baseline written with {len(found)} entries ({path.relative_to(ROOT)})")
        return 0
    base = collections.Counter(path.read_text(encoding="utf-8").splitlines()) if path.exists() else collections.Counter()
    now = collections.Counter(found)
    new, gone = sorted((now - base).elements()), sorted((base - now).elements())
    for x in new:
        print(f"NEW   {x}")
    for x in gone:
        print(f"GONE  {x}   (fixed: run `python scripts/ci_quality_gate.py {a.check} --update` and commit the smaller baseline)")
    print(f"{a.check}: {sum(now.values())} findings, {sum(base.values())} in the baseline, {len(new)} new, {len(gone)} gone")
    return 1 if new or gone else 0


if __name__ == "__main__":
    sys.exit(main())
