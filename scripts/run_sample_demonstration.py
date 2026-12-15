"""The repeatable sample demonstration: one command, offline, the same bytes every time.

  python scripts/run_sample_demonstration.py [OUT_DIR]          (make sample-demonstration; default OUT_DIR: outputs/sample_demonstration)

It loads the synthetic sample pack of the firm sample run (artifacts/firm_sample_run: six made-up documents and their checklist definition)
and puts it through the product's own steps, with no database, no network and no model:
  intake checks and text reading      intake.sandbox (the same sandbox as the product)
  reading each document               extraction.chain with the product's provider adapter, pointed at the EXISTING fake provider
                                      (tests/fake_provider.py) on a loopback port. The fake is not a model: it quotes labelled lines
  checking what was read              extraction.schema and extraction.verify, against the document's own words
  the checklist                       requirements.engine (a person accepts every document; unreadable files keep items unclear)
  the review queue                    api.queue.classify, the review screen's own lane and exception rules
  the chase draft                     drafts.compose, from the missing items only, marked DRAFT and NEVER sent
Everything it writes is labelled sample data. Nothing is sent anywhere: the only connection it opens is to the fake provider on 127.0.0.1.

Repeatability: the run date is fixed (AS_OF), JSON is written with sorted keys, and nothing that varies between runs (ports, timings) is
written. tests/test_sample_demonstration.py runs this script and compares every file with artifacts/sample_demonstration/expected/."""

import datetime as dt
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str((ROOT := pathlib.Path(__file__).resolve().parents[1]) / "src"))
sys.path.insert(1, str(ROOT / "tests"))
import httpx
from fake_provider import FakeProvider  # the existing stand-in provider, loopback only

from api import queue
from extraction import chain, providers
from sample_run import report, run

PACK = ROOT / "artifacts" / "firm_sample_run"
AS_OF = dt.date(2026, 10, 22)  # the pack's own date: fixed, so every run writes the same bytes
LABEL = "Sample data: made-up documents for a made-up business, read by a fake provider (not a model). Not a client record. Nothing is sent."
KEY_ENV = "SAMPLE_DEMONSTRATION_FAKE_KEY"
CFG = providers.ModelConfig("fake-provider", "gemini", "gemini-3.5-flash-lite", KEY_ENV)
DEFAULT_OUT = ROOT / "outputs" / "sample_demonstration"


def fake_reader(fake: FakeProvider, calls: list):
    """The product's extraction chain with one adapter, pointed at the fake provider on loopback. The key is a placeholder the fake ignores."""
    env = {f"MDA_PROVIDER_URL_{CFG.provider.upper()}": fake.url, KEY_ENV: "placeholder-for-the-fake-provider-not-a-key"}
    adapter = providers.adapter(CFG, env, transport=httpx.HTTPTransport())  # an explicit transport: no proxy from the environment

    def read(pages, client_names):
        res = chain.run([adapter], providers.Document(pages, None, None, len(pages)), reserve=lambda cfg: True, record=lambda a: None, max_calls=2)
        calls.append({"outcome": "ok" if res.ok else res.reason, "attempts": [a.outcome for a in res.attempts]})
        return res.raw if res.ok else None

    return read, adapter


def dump(obj) -> str:
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False, default=str) + "\n"


def documents(files) -> list[dict]:
    out = []
    for f in files:
        d = {
            "file": f.filename,
            "id": f.id,
            "sha256": f.sha256,
            "intake": {"accepted": f.accepted, "reason": f.reason, "kind": f.kind},
            "text_pages": len(f.pages) if f.pages is not None else None,
            "duplicate_of": f.duplicate_of,
        }
        if f.reply is not None:
            d["provider_reply"] = {"doc_type": f.reply.get("doc_type"), "fields": {k: v["text"] for k, v in (f.reply.get("fields") or {}).items() if v}}
        if f.verified is not None:
            d["checked"] = {
                "state": f.verified.state,
                "doc_type": f.verified.doc_type,
                "fields": {c.name: {"status": c.status, "flags": list(c.flags)} for c in f.verified.candidates if c.status != "absent"},
            }
        d["engine_state"] = {"upload": f.document.upload_state, "extraction": f.document.extraction_state}
        out.append(d)
    return out


def queue_row(result) -> dict:
    cl, draft = result["checklist"], result["draft"]
    # the draft has been made and nobody has approved it: the product's state for that is awaiting_approval
    q = queue.classify(cl, {"status": "awaiting_approval", "handoff": {}} if draft else None, None)
    exc = q["exception"]
    names = {f.id: f.filename for f in result["files"]}
    return {
        "client": result["definition"].client,
        "job": f"{cl['template']['title']}, {cl['period']['text']}",
        "lane": q["lane"],
        "group": q["group"],
        "chip": exc["chip"],
        "item": exc["item"],
        "document": names.get(exc["document"]),
        "severity": exc["severity"],
        "missing": [i["label"] for i in cl["items"] if i["state"] == "missing"],
        "needs_a_person": [i["label"] for i in cl["items"] if i["state"] == "unclear"],
        "draft": "made, awaiting approval, not sent" if draft else "none",
    }


def queue_text(row) -> str:
    lane = (row["lane"] or row["group"]).replace("_", " ")
    lines = [
        LABEL,
        "",
        "REVIEW QUEUE (one job)",
        "",
        f"Client:   {row['client']}",
        f"Job:      {row['job']}",
        f"Lane:     {lane}",
        f"Shown as: {row['chip']}" + (f" ({row['document']})" if row["document"] else ""),
        "",
        "Missing:",
        *(f"  - {m}" for m in row["missing"] or ["nothing"]),
        "Needs a person:",
        *(f"  - {m}" for m in row["needs_a_person"] or ["nothing"]),
        "",
        f"Chase draft: {row['draft']}",
    ]
    return "\n".join(lines) + "\n"


def draft_text(draft) -> str:
    if not draft:
        return f"{LABEL}\n\nNo DRAFT: nothing is missing outright.\n"
    return (
        f"{LABEL}\n\nDRAFT · NOT SENT. For a person at the firm to review. This demonstration cannot send email.\n\n"
        f"To: {draft['recipient']} (made up)\nSubject: {draft['subject']}\n\n{draft['body']}\n"
    )


def build(out: pathlib.Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    calls = []
    with FakeProvider() as fake:
        read, adapter = fake_reader(fake, calls)
        try:
            result = run.run(PACK / "checklist.yaml", PACK / "input", AS_OF, read=read)
        finally:
            adapter.close()
        paths = sorted({r["path"] for r in fake.requests})
        n_requests = len(fake.requests)
    row = queue_row(result)
    files = {
        "report.html": report.build(result),
        "checklist.json": dump({"label": LABEL, "checklist": result["checklist"]}),
        "documents.json": dump({"label": LABEL, "documents": documents(result["files"])}),
        "review_queue.json": dump({"label": LABEL, "queue": [row]}),
        "review_queue.txt": queue_text(row),
        "chase_draft.txt": draft_text(result["draft"]),
        "provider_calls.json": dump(
            {
                "label": LABEL,
                "provider": "the fake provider (tests/fake_provider.py) on 127.0.0.1, not a model",
                "config": {"id": CFG.id, "wire_format": CFG.provider, "model_id": CFG.model_id},
                "requests": n_requests,
                "request_paths": paths,
                "per_document": calls,
            }
        ),
    }
    pack = {
        f"pack/{p.relative_to(PACK).as_posix()}": hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted([PACK / "checklist.yaml", *(PACK / "input").iterdir()])
        if p.is_file()
    }
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
    manifest = [LABEL, "", "sha256 of every output file, then of the sample pack it was made from", ""]
    manifest += [f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}" for n in sorted(files)]
    manifest += [f"{h}  {n}" for n, h in pack.items()]
    (out / "MANIFEST.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    return {"out": out, "files": sorted([*files, "MANIFEST.txt"]), "row": row, "requests": n_requests}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out = pathlib.Path(argv[0]) if argv else DEFAULT_OUT
    try:
        r = build(out)
    except run.Refused as ex:
        print("REFUSED:\n" + "\n".join(f"  - {x}" for x in ex.lines), file=sys.stderr)
        return 2
    print(f"Sample demonstration written to {r['out']} ({len(r['files'])} files, {r['requests']} calls to the fake provider on 127.0.0.1).")
    print(
        f'Review queue: {r["row"]["client"]}, {(r["row"]["lane"] or r["row"]["group"]).replace("_", " ")}, shown as "{r["row"]["chip"]}". Chase draft: {r["row"]["draft"]}.'
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
