"""The firm sample run's demo input: six MADE-UP documents and a checklist definition, written to artifacts/firm_sample_run/input/.

  python scripts/build_firm_sample_demo.py [OUT_DIR]

Every name, business, date and amount here is invented; no real bank identifier appears (account numbers are "withheld", there are no sort
codes). The PDFs are written with reportlab's invariant mode, so the same script always writes the same bytes. The six documents show each
outcome the report has: a statement that matches but leaves a gap, a statement from the wrong year, an invoice that matches, an invoice from
the wrong period, an invoice billed to a different business, and a Word file the intake checks refuse."""

import io
import pathlib
import sys
import zipfile

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLIENT = "Harbour Lane Bakery Ltd"
CHECKLIST = """# The checklist definition for the demo sample run. Everything here is made up.
template: vat_quarterly                     # a built-in template key, or a path to a template YAML file next to this one
client: Harbour Lane Bakery Ltd             # the made-up client the examples belong to
client_aliases: []                          # other names the client trades under, if the examples use them
period: {start: 2026-01-01, end: 2026-03-31}
facts:                                      # answers to the template's questions; leave one out and the report asks a person
  bank_accounts: [Main current account]
  issued_credit_notes: false
  vat_scheme: standard
practice: Example Practice (sample)
recipient: accounts@harbour-lane-bakery.example.test   # must be a made-up address on a reserved domain
"""


def pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    c.setTitle("Sample document (made up)")
    y = 800
    for i, line in enumerate(lines):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 16 if i == 0 else 10.5)
        c.drawString(56, y, line)
        y -= 24 if i == 0 else 16
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(56, 40, "Made-up example for a sample run. Not a real document.")
    c.showPage()
    c.save()
    return buf.getvalue()


def statement(period: str, rows: list[tuple[str, str, str]], closing: str) -> bytes:
    return pdf(
        [
            "Bank statement",
            "Bank: Example Bank (sample)",
            f"Account holder: {CLIENT}",
            "Account: Main current account (number withheld)",
            f"Statement period: {period}",
            "",
            "Date | Details | Amount",
            *(f"{d} | {t} | {a}" for d, t, a in rows),
            "",
            f"Closing balance: {closing}",
        ]
    )


def invoice(supplier: str, billed: str, date: str, number: str, lines: list[tuple[str, str]], total: str) -> bytes:
    return pdf(
        [
            "Invoice",
            f"From: {supplier}",
            "VAT number: GB 000 0000 00 (sample)",
            f"Bill to: {billed}",
            f"Invoice date: {date}",
            f"Invoice reference: {number}",
            "",
            *(f"{d} | {a}" for d, a in lines),
            "",
            f"Total due: {total}",
        ]
    )


def docx() -> bytes:
    """A minimal Word file (a ZIP of XML parts) with fixed timestamps: the intake checks refuse Office files, so it is never read."""
    parts = {
        "[Content_Types].xml": '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="xml" ContentType="application/xml"/></Types>',
        "word/document.xml": '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body><w:p><w:r><w:t>Supplier order form (made up)</w:t></w:r></w:p></w:body></w:document>",
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), text)
    return buf.getvalue()


def build(out: pathlib.Path) -> list[pathlib.Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "statement-jan-feb-2026.pdf": statement(
            "1 January 2026 to 28 February 2026",
            [
                ("2 January 2026", "Card takings", "£1,240.00"),
                ("14 January 2026", "Millstone Flour Co", "-£286.10"),
                ("3 February 2026", "Card takings", "£1,315.50"),
                ("27 February 2026", "Rent, Harbour Lane unit", "-£950.00"),
            ],
            "£4,812.35",
        ),
        "statement-jan-mar-2025.pdf": statement(
            "1 January 2025 to 31 March 2025",
            [("6 January 2025", "Card takings", "£1,102.00"), ("21 March 2025", "Rent, Harbour Lane unit", "-£925.00")],
            "£3,207.80",
        ),
        "invoice-flour-feb-2026.pdf": invoice(
            "Millstone Flour Co (sample)",
            CLIENT,
            "14 February 2026",
            "MF-2026-114",
            [("Strong white flour, 16 x 16 kg", "£265.33"), ("VAT at 20%", "£53.07")],
            "£318.40",
        ),
        "invoice-oven-service-nov-2025.pdf": invoice(
            "Ovenwise Engineers (sample)", CLIENT, "3 November 2025", "OW-7731", [("Annual oven service", "£180.00"), ("VAT at 20%", "£36.00")], "£216.00"
        ),
        "invoice-van-hire-mar-2026.pdf": invoice(
            "Roadline Vans (sample)",
            "Harbour Lane Bistro Ltd",
            "9 March 2026",
            "RV-0412",
            [("Van hire, 2 days", "£120.00"), ("VAT at 20%", "£24.00")],
            "£144.00",
        ),
        "supplier-order-form.docx": docx(),
    }
    written = []
    for name, data in files.items():
        (out / name).write_bytes(data)
        written.append(out / name)
    return written


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    base = pathlib.Path(argv[0]) if argv else ROOT / "artifacts" / "firm_sample_run"
    for p in build(base / "input"):
        print(p.relative_to(base))
    (base / "checklist.yaml").write_text(CHECKLIST, encoding="utf-8")
    print("checklist.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
