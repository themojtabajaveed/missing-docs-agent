"""The repeatable sample demonstration (scripts/run_sample_demonstration.py, make sample-demonstration; branch sample-demo-repeatable).

Proves: the command runs offline and writes the same bytes on every run, equal to the committed artifacts/sample_demonstration/expected/;
the documents are read by the product's extraction chain against the fake provider on 127.0.0.1 only; every output is labelled sample data;
the chase draft is marked DRAFT and NOT SENT; an unreadable file keeps its items unclear (the product's rule, unchanged); and the walkthrough
for viewers makes no claim this demonstration cannot back up."""

import json
import pathlib
import re
import socket
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED = ROOT / "artifacts" / "sample_demonstration" / "expected"
SCRIPT = ROOT / "scripts" / "run_sample_demonstration.py"
WALKTHROUGH = ROOT / "docs" / "sample_demo" / "WALKTHROUGH.md"
LABEL = "Sample data: made-up documents for a made-up business, read by a fake provider (not a model). Not a client record. Nothing is sent."


def run_command(out: pathlib.Path) -> subprocess.CompletedProcess:
    # a bare environment: no keys, no proxy settings, nothing from the developer's shell
    return subprocess.run([sys.executable, str(SCRIPT), str(out)], cwd=ROOT, capture_output=True, text=True, timeout=300, env={"PATH": "/usr/bin:/bin"})


@pytest.fixture(scope="module")
def two_runs(tmp_path_factory):
    a, b = tmp_path_factory.mktemp("first"), tmp_path_factory.mktemp("second")
    ra, rb = run_command(a), run_command(b)
    assert ra.returncode == 0 and rb.returncode == 0, (ra.stderr[-800:], rb.stderr[-800:])
    return a, b, ra.stdout


def files(d: pathlib.Path) -> dict:
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def test_two_runs_write_the_same_bytes_as_the_committed_expected_output(two_runs):
    a, b, _ = two_runs
    fa, fb, fe = files(a), files(b), files(EXPECTED)
    assert (
        sorted(fa)
        == sorted(fe)
        == [
            "MANIFEST.txt",
            "chase_draft.txt",
            "checklist.json",
            "documents.json",
            "provider_calls.json",
            "report.html",
            "review_queue.json",
            "review_queue.txt",
        ]
    )
    assert fa == fb, [n for n in fa if fa[n] != fb.get(n)]
    differ = [n for n in fe if fa[n] != fe[n]]
    assert not differ, (
        f"{differ} differ from artifacts/sample_demonstration/expected/; if the change is intended, run `make sample-demonstration` and copy the folder"
    )


def test_the_manifest_covers_every_output_and_the_sample_pack(two_runs):
    import hashlib

    a, _, _ = two_runs
    lines = [line for line in (a / "MANIFEST.txt").read_text().splitlines() if re.match(r"^[0-9a-f]{64}  ", line)]
    named = {line[66:]: line[:64] for line in lines}
    for n, data in files(a).items():
        if n != "MANIFEST.txt":
            assert named[n] == hashlib.sha256(data).hexdigest(), n
    pack = ROOT / "artifacts" / "firm_sample_run"
    for n in [k for k in named if k.startswith("pack/")]:
        assert named[n] == hashlib.sha256((pack / n[5:]).read_bytes()).hexdigest(), n
    assert len([k for k in named if k.startswith("pack/input/")]) == 6


def test_documents_are_read_through_the_fake_provider_on_loopback_only(two_runs):
    a, _, stdout = two_runs
    calls = json.loads((a / "provider_calls.json").read_text())
    assert calls["requests"] == 5 and all(d["outcome"] == "ok" for d in calls["per_document"]), "five readable documents, one call each"
    assert calls["request_paths"] == ["/models/gemini-3.5-flash-lite:generateContent"] and "127.0.0.1" in calls["provider"]
    docs = {d["file"]: d for d in json.loads((a / "documents.json").read_text())["documents"]}
    assert docs["supplier-order-form.docx"]["intake"] == {"accepted": False, "reason": "archive_refused", "kind": None}
    assert "provider_reply" not in docs["supplier-order-form.docx"], "a refused file is never sent to a reader"
    assert all(d["checked"]["state"] in ("extracted", "needs_review") for n, d in docs.items() if n.endswith(".pdf"))
    assert "5 calls to the fake provider on 127.0.0.1" in stdout


def test_the_review_queue_and_the_draft(two_runs):
    a, _, _ = two_runs
    q = json.loads((a / "review_queue.json").read_text())["queue"]
    assert len(q) == 1 and q[0]["lane"] == "needs_decision" and q[0]["chip"] == "Wrong period" and q[0]["document"] == "statement-jan-mar-2025.pdf"
    assert q[0]["draft"] == "made, awaiting approval, not sent"
    d = (a / "chase_draft.txt").read_text()
    assert "DRAFT · NOT SENT" in d and "This demonstration cannot send email." in d and "(made up)" in d
    assert "Copies of the sales invoices" in d and "covering 1 March 2026 to 31 March 2026" in d
    html = (a / "report.html").read_text()
    assert "DRAFT · NOT SENT" in html and html.count("Sample run on fictional or anonymised examples. Not a client record. Nothing is sent.") == 2


def test_every_output_is_labelled_sample_data(two_runs):
    a, _, _ = two_runs
    for n, data in files(a).items():
        text = data.decode("utf-8")
        if n.endswith(".json"):
            assert json.loads(text)["label"] == LABEL, n
        elif n.endswith(".txt"):
            assert text.startswith(LABEL + "\n"), n
        else:
            assert "Sample run on fictional or anonymised examples" in text, n


def test_an_unreadable_reply_is_noted_on_the_items_and_they_are_still_chased(tmp_path, monkeypatch):
    """When the reader gives no valid reply, the file is unreadable: the items it might have filled are still missing and still chased, each
    noting that a document could not be read, and the draft tells the client a file could not be read."""
    sys.path[:0] = [str(ROOT / "scripts")]
    import datetime as dt

    from drafts import compose
    from sample_run import run

    pack = ROOT / "artifacts" / "firm_sample_run"
    r = run.run(pack / "checklist.yaml", pack / "input", dt.date(2026, 10, 22), read=lambda pages, names: None)
    outstanding = ["sales_invoices", "purchase_invoices", "bank_statements@main_current_account"]
    items = {i["key"]: i for i in r["checklist"]["items"]}
    for key in outstanding:
        assert items[key]["state"] == "missing", (key, items[key]["state"])
        assert "documents_could_not_be_read" in items[key]["reasons"], (key, items[key]["reasons"])
    assert r["draft"] is not None, "an unreadable file does not stop the chase for what is still outstanding"
    assert [i["key"] for i in r["draft"]["items"]] == outstanding, "the draft chases exactly the items the file might have filled"
    assert compose.UNREADABLE_NOTE in r["draft"]["body"], "the draft says a file could not be read"


def test_no_connection_leaves_this_machine(monkeypatch, tmp_path):
    sys.path[:0] = [str(ROOT / "scripts")]
    import run_sample_demonstration as demo

    opened, real = [], socket.socket.connect

    def connect(self, addr):
        opened.append(addr)
        if not (isinstance(addr, tuple) and addr[0] in ("127.0.0.1", "::1")):
            raise OSError("blocked: not loopback")
        return real(self, addr)

    monkeypatch.setattr(socket.socket, "connect", connect)
    demo.build(tmp_path / "out")
    assert opened and all(a[0] == "127.0.0.1" for a in opened)


def test_the_walkthrough_says_what_the_demo_does_not_show_and_claims_nothing_more():
    t = WALKTHROUGH.read_text()
    assert "make sample-demonstration" in t and "## What this demo does not show" in t
    limits = t.split("## What this demo does not show", 1)[1]
    for must in ("sample documents", "fake provider", "not a real reader", "unclear", "real client data", "not been tested", "accuracy"):
        assert must in limits.lower() or must in limits, must
    for name in re.findall(r"\]\(([^)]+\.png)\)", t):
        assert (WALKTHROUGH.parent / name).is_file(), name
    assert 3 <= len(re.findall(r"!\[[^\]]*\]\([^)]+\.png\)", t)) <= 4
    low = t.lower()
    for never in (r"\bguarantee", r"production-ready", r"\blive\b", r"\blaunch(ed)?\b", r"\baml\b", r"money laundering", r"£\s?\d", r"\bprice", r"\bgbp\b"):
        assert not re.search(never, low), never
    assert "\u2014" not in t
