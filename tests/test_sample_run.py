"""The firm sample run (src/sample_run, branch firm-sample-run): a folder of made-up example documents and a checklist definition in, one
self-contained HTML report out.

Proves: the demo input builds the committed example report exactly; every document lands in the outcome it was made for, from the product's
own intake checks, verifier and checklist engine; the banner is at the top and the bottom and repeats on printed pages; the chase draft is
marked DRAFT and NOT SENT and is exactly drafts.compose's text; the report loads nothing from anywhere; a sort code, an account number or an
IBAN in a file's name or text refuses the whole run, says where and never prints the number; and the kit has no network or email code."""

import datetime as dt
import html as H
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

from sample_run import __main__ as cli
from sample_run import guard, report, run

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEMO = ROOT / "artifacts" / "firm_sample_run"
AS_OF = dt.date(2026, 10, 22)


def build(tmp_path, documents=DEMO / "input", checklist=DEMO / "checklist.yaml"):
    out = tmp_path / "report.html"
    code = cli.main(["--checklist", str(checklist), "--documents", str(documents), "--out", str(out), "--as-of", AS_OF.isoformat()])
    return code, out


def demo_copy(tmp_path) -> pathlib.Path:
    d = tmp_path / "input"
    shutil.copytree(DEMO / "input", d)
    return d


def test_the_demo_input_is_what_the_generator_writes(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "scripts/build_firm_sample_demo.py"), str(tmp_path)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    made = sorted(p.name for p in (tmp_path / "input").iterdir())
    assert made == sorted(p.name for p in (DEMO / "input").iterdir()) and len(made) == 6
    for name in made:
        assert (tmp_path / "input" / name).read_bytes() == (DEMO / "input" / name).read_bytes(), name
    assert (tmp_path / "checklist.yaml").read_text() == (DEMO / "checklist.yaml").read_text()


def test_the_report_builds_and_matches_the_committed_example(tmp_path):
    code, out = build(tmp_path)
    assert code == 0 and out.exists()
    assert out.read_text() == (DEMO / "report.html").read_text(), "re-run the README's command to refresh artifacts/firm_sample_run/report.html"


def test_each_document_lands_in_the_outcome_it_was_made_for():
    r = run.run(DEMO / "checklist.yaml", DEMO / "input", AS_OF)
    groups = {row["file"].filename: row["group"] for row in report.classify(r["files"], r["checklist"])}
    assert groups == {
        "invoice-flour-feb-2026.pdf": "matched",
        "statement-jan-feb-2026.pdf": "matched",
        "invoice-oven-service-nov-2025.pdf": "wrong_period",
        "statement-jan-mar-2025.pdf": "wrong_period",
        "invoice-van-hire-mar-2026.pdf": "person",
        "supplier-order-form.docx": "unsupported",
    }
    states = {i["key"]: i["state"] for i in r["checklist"]["items"]}
    assert states == {
        "sales_invoices": "missing",
        "purchase_invoices": "unclear",
        "bank_statements@main_current_account": "missing",
        "credit_notes": "not_applicable",
        "flat_rate_turnover": "not_applicable",
        "retail_takings": "not_applicable",
    }
    assert not any(i["evidence"] for i in r["checklist"]["items"]), "nothing is accepted without a person"
    for f in r["files"]:
        if f.verified:
            assert all(c.status in ("verified", "absent") for c in f.verified.candidates), f.filename


def test_the_banner_is_at_the_top_and_bottom_and_on_every_printed_page(tmp_path):
    _, out = build(tmp_path)
    html = out.read_text()
    assert report.BANNER == "Sample run on fictional or anonymised examples. Not a client record. Nothing is sent."
    assert html.count(f"data-banner>{report.BANNER}</p>") == 2
    body = html.split("<body>", 1)[1].split("</body>", 1)[0].strip()
    assert body.startswith('<p class="demo-banner sr-banner"') and body.endswith(f"data-banner>{report.BANNER}</p>"), "first and last thing on the page"
    assert re.search(r"@media print \{\s*\.sr-banner \{ position: fixed; top: 0;", html), "the banner repeats at the top of each printed page"


def test_the_chase_draft_is_marked_draft_and_not_sent(tmp_path):
    _, out = build(tmp_path)
    html = out.read_text()
    r = run.run(DEMO / "checklist.yaml", DEMO / "input", AS_OF)
    assert "DRAFT · NOT SENT" in html and "This kit cannot send email; nothing has been sent." in html
    assert "Chase email DRAFT, for a person to review" in html
    pre = re.search(r'<div class="sr-draft" data-draft>.*?<pre>(.*?)</pre>', html, re.S).group(1)
    assert H.unescape(pre) == r["draft"]["body"], "the draft is exactly drafts.compose's text"
    assert "Sales invoices" not in pre and "copies of the sales invoices" in pre.lower() and "1 March 2026 to 31 March 2026" in pre
    assert r["draft"]["recipient"].endswith(".example.test")


def test_with_nothing_missing_there_is_no_draft():
    r = run.run(DEMO / "checklist.yaml", DEMO / "input", AS_OF)
    html = report.build({**r, "draft": None})
    assert "No DRAFT." in html and "DRAFT · NOT SENT" not in html and "<pre>" not in html


def test_the_report_loads_nothing_and_runs_no_script(tmp_path):
    _, out = build(tmp_path)
    html = out.read_text()
    assert "<script" not in html.lower() and "<link" not in html.lower() and "@import" not in html
    urls = re.findall(r"https?://[^\s\"'<>)]+", html)
    assert set(urls) <= {"http://www.w3.org/2000/svg"}, urls  # the inline symbol's namespace name, never fetched
    assert not re.search(r"""(src|href)\s*=\s*["']?(https?:)?//""", html) and not re.search(r"url\((?!\"data:)", html)
    assert "default-src 'none'" in html


@pytest.mark.parametrize(
    "name,text,kind",
    [
        ("bank-note.csv", "Date,Details\n1 January 2026,Sort code: 12-34-56\n", "sort code"),
        ("bank-note.csv", "Date,Details\n1 January 2026,sort code 123456\n", "sort code"),
        ("bank-note.csv", "Date,Details\n1 January 2026,Account 41234567\n", "eight-digit bank account number"),
        ("bank-note.csv", "Date,Details\n1 January 2026,IBAN GB33 BUKB 2020 1555 5555 55\n", "UK IBAN"),
        ("statement-41234567.csv", "Date,Details\n1 January 2026,Card takings\n", "eight-digit bank account number"),
    ],
)
def test_a_bank_identifier_refuses_the_whole_run_and_says_where(tmp_path, capsys, name, text, kind):
    docs = demo_copy(tmp_path)
    (docs / name).write_text(text)
    code, out = build(tmp_path, documents=docs)
    err = capsys.readouterr().err
    assert code == 2 and not out.exists(), "a refused run writes no report"
    assert "REFUSED" in err and name in err and kind in err
    for number in ("12-34-56", "123456", "41234567", "GB33", "5555"):
        assert number not in err.replace(name, ""), "the number itself is never printed"


def test_the_guard_leaves_ordinary_values_alone():
    ok = [
        "Invoice date: 14 February 2026",
        "Period: 2026-01-01 to 2026-03-31",
        "VAT number: GB 000 0000 00 (sample)",
        "Invoice reference: MF-2026-114",
        "Total due: £1,318.40",
        "Phone: 01632 960 123",
        "Account: Main current account (number withheld)",
    ]
    assert guard.scan_text("x", ["\n".join(ok)]) == []
    bad = ["12-34-56", "12 34 56", "Sort-code: 12.34.56", "acct 12345678", "GB33BUKB20201555555555"]
    assert [h.kind for h in guard.scan_text("x", ["\n".join(bad)])] == ["sort_code", "sort_code", "sort_code", "account_number", "iban"]


def test_a_real_looking_recipient_or_a_bad_definition_is_refused(tmp_path, capsys):
    for body, why in (("recipient: someone@gmail.com\n", "made-up address"), ("", None), ("period: {start: 2026-03-31, end: 2026-01-01}\n", "ends before")):
        d = tmp_path / "c.yaml"
        base = "template: vat_quarterly\nclient: Harbour Lane Bakery Ltd\n" + (
            "" if body.startswith("period") else "period: {start: 2026-01-01, end: 2026-03-31}\n"
        )
        d.write_text(base + body)
        code, out = build(tmp_path, checklist=d)
        err = capsys.readouterr().err
        if why:
            assert code == 2 and why in err and not out.exists()
        else:
            assert code == 0 and "client@example.test" in out.read_text()
            out.unlink()


def test_the_kit_has_no_network_or_email_code():
    src = "\n".join(p.read_text() for p in (ROOT / "src/sample_run").glob("*.py"))
    src += (ROOT / "scripts/build_firm_sample_demo.py").read_text()
    assert not re.search(r"\b(smtplib|httpx|requests|urllib\.request|http\.client|socket|ftplib|imaplib|poplib|webbrowser|email\.mime)\b", src)
    code = (
        "import sys; sys.path.insert(0, 'src'); import datetime as dt, pathlib; from sample_run import run, report; "
        "r = run.run(pathlib.Path('artifacts/firm_sample_run/checklist.yaml'), pathlib.Path('artifacts/firm_sample_run/input'), dt.date(2026, 10, 22)); "
        "report.build(r); "
        "print(sorted(m for m in sys.modules if m.split('.')[0] in ('smtplib', 'httpx', 'requests', 'http', 'ftplib', 'imaplib', 'poplib', 'webbrowser', "
        "'dispatch', 'extract', 'mdb', 'psycopg', 'psycopg2') or m in ('urllib.request', 'email.mime', 'extraction.providers', 'extraction.chain')))"
    )
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120, env={"PATH": "/usr/bin:/bin"})
    assert r.returncode == 0 and r.stdout.strip() == "[]", (r.stdout, r.stderr[-500:])


def test_no_connection_is_opened_while_a_run_is_made(monkeypatch, tmp_path):
    import socket

    opened = []
    monkeypatch.setattr(socket.socket, "connect", lambda self, addr: opened.append(addr) or (_ for _ in ()).throw(OSError("blocked")))
    monkeypatch.setattr(socket, "create_connection", lambda *a, **k: opened.append(a) or (_ for _ in ()).throw(OSError("blocked")))
    code, _ = build(tmp_path)
    assert code == 0 and opened == []


def test_a_photo_goes_to_a_person_and_a_locked_pdf_is_refused(tmp_path):
    import io

    from PIL import Image
    from reportlab.lib import pdfencrypt
    from reportlab.pdfgen import canvas

    docs = tmp_path / "input"
    docs.mkdir()
    shutil.copy(DEMO / "input" / "invoice-flour-feb-2026.pdf", docs)
    b = io.BytesIO()
    Image.new("RGB", (60, 40), "white").save(b, "PNG")
    (docs / "receipt-photo.png").write_bytes(b.getvalue())
    b = io.BytesIO()
    c = canvas.Canvas(b, encrypt=pdfencrypt.StandardEncryption("pw", canPrint=0))
    c.drawString(50, 750, "Invoice")
    c.showPage()
    c.save()
    (docs / "locked.pdf").write_bytes(b.getvalue())
    r = run.run(DEMO / "checklist.yaml", docs, AS_OF)
    groups = {row["file"].filename: row["group"] for row in report.classify(r["files"], r["checklist"])}
    assert groups == {"invoice-flour-feb-2026.pdf": "matched", "receipt-photo.png": "unread", "locked.pdf": "unsupported"}
    assert "password-protected" in report.build(r)


def test_files_the_guard_could_not_read_are_named_in_a_warning(tmp_path, capsys):
    docs = demo_copy(tmp_path)
    code, _ = build(tmp_path, documents=docs)
    out = capsys.readouterr().out
    assert code == 0 and "WARNING: the guard could not check these files for bank details" in out
    assert out.strip().endswith("supplier-order-form.docx"), "only the file without a readable text layer is named"
