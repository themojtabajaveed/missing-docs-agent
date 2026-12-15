"""PYTHONPATH=src python -m sample_run --checklist DEFINITION.yaml --documents FOLDER --out REPORT.html [--as-of YYYY-MM-DD]

Exit codes: 0 the report was written; 2 the run was refused (each reason is printed, and no report is written); 1 something else failed."""

import argparse
import datetime as dt
import pathlib
import sys

from intake.sandbox import SandboxError

from . import report, run


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sample_run", description="A sample run on FICTIONAL or ANONYMISED example documents. Nothing is sent.")
    ap.add_argument("--checklist", required=True, type=pathlib.Path, help="the checklist definition (YAML): template, client, period, facts")
    ap.add_argument("--documents", required=True, type=pathlib.Path, help="the folder of example documents (never real client records)")
    ap.add_argument("--out", required=True, type=pathlib.Path, help="where to write the HTML report")
    ap.add_argument("--as-of", type=dt.date.fromisoformat, default=None, help="the run date shown in the report (default: today)")
    a = ap.parse_args(argv)
    try:
        result = run.run(a.checklist, a.documents, a.as_of or dt.date.today())
    except run.Refused as ex:
        print("REFUSED: nothing was read further and no report was written.", file=sys.stderr)
        for line in ex.lines:
            print(f"  - {line}", file=sys.stderr)
        print("Remove real client records from the folder, or replace each flagged number in the example, then run again.", file=sys.stderr)
        return 2
    except SandboxError as ex:
        print(f"FAILED: the document sandbox could not run ({ex}). No report was written.", file=sys.stderr)
        return 1
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(report.build(result), encoding="utf-8")
    cl = result["checklist"]
    print(f"Report written: {a.out}")
    print(
        f"{len(result['files'])} documents · "
        + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in cl["summary"].items() if v)
        + (" · chase DRAFT made (not sent)" if result["draft"] else " · no DRAFT: nothing missing outright")
    )
    unscreened = [f.filename for f in result["files"] if f.pages is None]
    if unscreened:  # a picture, a scan or a refused file has no text the guard could check
        print(
            "WARNING: the guard could not check these files for bank details, because it could not read their text. A person checks them "
            "by eye before the report is shared: " + ", ".join(unscreened)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
