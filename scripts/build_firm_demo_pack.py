"""The firm demonstration's sample pack: twelve MADE-UP documents for one made-up client and one VAT quarter, their checklist definition, and
an answer key saying what each document actually shows. Written to artifacts/firm_demo/pack/.

  python scripts/build_firm_demo_pack.py [OUT_DIR]        (make firm-demo-pack)

Everything here is invented: the client, its customers and suppliers, the bank, every date and amount. No real bank identifier appears
(account numbers are "withheld", there are no sort codes, VAT numbers are zeros). The same script always writes the same bytes: the PDFs use
reportlab's invariant mode and the pictures a fixed random seed.

Layout. Invoices and receipts follow the layout of the measured test documents (data/eval/dev_v1): a heading that names the kind (SALES
INVOICE, PURCHASE INVOICE, PURCHASE RECEIPT), then "Supplier:" and "Billed to:" lines. That is deliberate: the measured figures the demo prints
describe documents laid out like that, and nothing else. None of these files is a test-set file, and none of the names is.

What the pack holds on purpose:
  - a sales invoice as a text PDF and a sales invoice as a PHOTO (the photo is the case prompt v4.2 got wrong: issuer given as the counterparty)
  - purchases as a text PDF, an image-only scan and a receipt photo
  - one purchase invoice whose text layer is OCR-damaged (the weakest measured category: 2 of 10 right)
  - a bank statement for January and February only, so March is MISSING
  - an invoice from before the quarter, an invoice billed to a different business, an invoice whose date reads two ways
  - a Word file the intake checks refuse, and a photo of cinema tickets (not a business document)
The answer key (answer_key.json) is what each document shows by construction, in the measured test set's label conventions
(docs/EVAL_LABELLING.md): on a purchase the counterparty is the supplier, on a sales invoice it is the customer billed, on a statement the bank."""

import io
import json
import pathlib
import random
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "artifacts" / "firm_demo" / "pack"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
CLIENT = "Harbour Lane Bakery Ltd"
MARK = "Made-up example for a demonstration. Not a real document."
CHECKLIST = """# The checklist definition for the firm demonstration. Everything here is made up.
template: vat_quarterly
client: Harbour Lane Bakery Ltd
client_aliases: []
period: {start: 2026-01-01, end: 2026-03-31}
facts:
  bank_accounts: [Main current account]
  issued_credit_notes: false
  vat_scheme: standard
practice: Example Practice (sample)
recipient: accounts@harbour-lane-bakery.example.test
"""


def text_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    c.setTitle("Sample document (made up)")
    y = 800
    for i, line in enumerate(lines):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 15 if i == 0 else 11)
        c.drawString(60, y, line)
        y -= 24 if i == 0 else 18
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(60, 40, MARK)
    c.showPage()
    c.save()
    return buf.getvalue()


def photo(r: random.Random, lines: list[str], rot: float = 6.0) -> Image.Image:
    """A photographed page: warm paper, slight jitter, speckle, a small rotation and blur (the measured test set's photo recipe)."""
    font = ImageFont.truetype(FONT, 20)
    lines = [*lines, "", MARK]
    img = Image.new("RGB", (760, 100 + 32 * len(lines)), (240, 235, 222))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        d.text((36 + r.randint(-5, 5), 36 + 32 * i + r.randint(-3, 3)), line, fill=(28, 28, 62), font=font)
    for _ in range(1500):
        x, y, g = r.randrange(img.width), r.randrange(img.height), r.randint(150, 225)
        d.point((x, y), fill=(g, g, g))
    return img.rotate(r.uniform(-rot, rot), expand=True, fillcolor=(80, 80, 80)).filter(ImageFilter.GaussianBlur(r.uniform(0.6, 1.2)))


def png(img) -> bytes:
    b = io.BytesIO()
    img.convert("L").save(b, "PNG", optimize=True)
    return b.getvalue()


def jpeg(img, q=70) -> bytes:
    b = io.BytesIO()
    img.convert("RGB").save(b, "JPEG", quality=q)
    return b.getvalue()


def scanned_pdf(r: random.Random, lines: list[str]) -> bytes:
    """A page scanned to PDF: a picture of the page and no text layer at all."""
    im = ImageReader(io.BytesIO(jpeg(photo(r, lines, rot=2.0).convert("L"), 75)))
    w, h = im.getSize()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    s = min((A4[0] - 60) / w, (A4[1] - 60) / h)
    c.drawImage(im, 30, A4[1] - 30 - h * s, w * s, h * s)
    c.showPage()
    c.save()
    return buf.getvalue()


def invoice(title: str, supplier: str, billed: str, date_line: str, ref: str, lines: list[tuple[str, str]], total_line: str, vat=True) -> list[str]:
    return [
        title,
        f"Supplier: {supplier}",
        f"Billed to: {billed}",
        date_line,
        f"Reference: {ref}",
        *(["VAT No: GB 000 0000 00 (sample)"] if vat else []),
        *(f"{d} ........ {a}" for d, a in lines),
        total_line,
    ]


def docx() -> bytes:
    """A minimal Word file with fixed timestamps: the intake checks refuse Office files, so it is never read."""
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


def key(doc_type, issuer, billed_to, counterparty, date, total, why, **extra) -> dict:
    return {
        "doc_type": doc_type,
        "issuer": issuer,
        "addressed_to": billed_to,
        "counterparty": counterparty,
        "date": date,
        "total": total,
        "why_in_pack": why,
        **extra,
    }


def pack() -> list[tuple[str, bytes, dict]]:
    r = random.Random(20261210)
    out = []

    L = invoice(
        "SALES INVOICE",
        CLIENT,
        "Quayside Cafe (sample)",
        "Invoice date: 21 January 2026",
        "HLB-0107",
        [("Sourdough loaves, 60", "£240.00"), ("Pastries, 120", "£165.00"), ("VAT at 20%", "£81.00")],
        "Total GBP: £486.00",
    )
    out.append(
        (
            "sales-invoice-HLB-0107.pdf",
            text_pdf(L),
            key(
                "sales_invoice",
                CLIENT,
                "Quayside Cafe (sample)",
                "Quayside Cafe (sample)",
                "2026-01-21",
                486.00,
                "A sales invoice the client issued, as a text PDF: issuer and customer can be checked against its text.",
            ),
        )
    )

    L = invoice(
        "SALES INVOICE",
        CLIENT,
        "Netherby Hotel (sample)",
        "Invoice date: 12 March 2026",
        "HLB-0119",
        [("Breakfast bread, March", "£780.00"), ("Celebration cake", "£165.00"), ("VAT at 20%", "£189.00")],
        "Total GBP: £1,134.00",
    )
    out.append(
        (
            "sales-invoice-HLB-0119-photo.jpg",
            jpeg(photo(r, L)),
            key(
                "sales_invoice",
                CLIENT,
                "Netherby Hotel (sample)",
                "Netherby Hotel (sample)",
                "2026-03-12",
                1134.00,
                "A sales invoice as a PHOTO: the case prompt v4.2 got wrong (issuer given as the counterparty). "
                "A reading from a picture cannot be checked against text, so a person always reads it.",
            ),
        )
    )

    L = invoice(
        "PURCHASE INVOICE",
        "Millstone Flour Co (sample)",
        CLIENT,
        "Invoice date: 14 February 2026",
        "MF-2026-114",
        [("Strong white flour, 16 x 16 kg", "£265.33"), ("VAT at 20%", "£53.07")],
        "Total GBP: £318.40",
    )
    out.append(
        (
            "purchase-invoice-millstone-flour.pdf",
            text_pdf(L),
            key(
                "purchase_invoice",
                "Millstone Flour Co (sample)",
                CLIENT,
                "Millstone Flour Co (sample)",
                "2026-02-14",
                318.40,
                "A purchase invoice as a text PDF: the supplier is both issuer and counterparty.",
            ),
        )
    )

    L = invoice(
        "PURCHASE INVOICE",
        "Corbett Packaging (sample)",
        CLIENT,
        "Invoice date: 5 March 2026",
        "CP-88213",
        [("Cake boxes, 400", "£177.25"), ("VAT at 20%", "£35.45")],
        "Total GBP: £212.70",
    )
    out.append(
        (
            "purchase-invoice-corbett-packaging-scan.pdf",
            scanned_pdf(r, L),
            key(
                "purchase_invoice",
                "Corbett Packaging (sample)",
                CLIENT,
                "Corbett Packaging (sample)",
                "2026-03-05",
                212.70,
                "A purchase invoice scanned to PDF, with no text layer: a person reads it.",
            ),
        )
    )

    L = [
        "PURCHASE RECEIPT",
        "Supplier: Kestrel Fuel Station (sample)",
        f"Billed to: {CLIENT}",
        "Paid on: 18 January 2026",
        "Diesel, 41.2 litres ........ £62.15",
        "Amount due: £62.15",
    ]
    out.append(
        (
            "receipt-kestrel-fuel-photo.png",
            png(photo(r, L)),
            key(
                "purchase_receipt",
                "Kestrel Fuel Station (sample)",
                CLIENT,
                "Kestrel Fuel Station (sample)",
                "2026-01-18",
                62.15,
                "A receipt as a photo: a person reads it.",
            ),
        )
    )

    printed = "Fen1ow Dairy (samp1e)"  # OCR damage: l read as 1, as in the measured ocr_noise category
    L = [
        "PURCHA5E INV0ICE",
        f"Supplier: {printed}",
        f"Billed to: {CLIENT}",
        "Invoice date: 9 February 2026",
        "Reference: FD-2207",
        "Butter and cream ........ £154.50",
        "VAT at 20% ........ £30.90",
        "Tota1 GBP: £185.40",
    ]
    out.append(
        (
            "purchase-invoice-fenlow-dairy-ocr.pdf",
            text_pdf(L),
            key(
                "purchase_invoice",
                "Fenlow Dairy (sample)",
                CLIENT,
                "Fenlow Dairy (sample)",
                "2026-02-09",
                185.40,
                "A purchase invoice whose text layer is OCR-damaged (the weakest measured category, 2 of 10 right). "
                "The supplier's name is printed as “Fen1ow Dairy (samp1e)”; the business is Fenlow Dairy.",
                printed_counterparty=printed,
            ),
        )
    )

    L = [
        "BANK STATEMENT",
        "Bank: Example Bank (sample)",
        f"Account holder: {CLIENT}",
        "Account: Main current account (number withheld)",
        "Statement period: 1 January 2026 to 28 February 2026",
        "",
        "2 January 2026 | Card takings | £1,240.00",
        "14 January 2026 | Millstone Flour Co | -£286.10",
        "3 February 2026 | Card takings | £1,315.50",
        "27 February 2026 | Rent, Harbour Lane unit | -£950.00",
        "",
        "Closing balance: £4,812.35",
    ]
    out.append(
        (
            "bank-statement-jan-feb-2026.pdf",
            text_pdf(L),
            key(
                "bank_statement",
                "Example Bank (sample)",
                CLIENT,
                "Example Bank (sample)",
                "2026-02-28",
                None,
                "A bank statement for January and February only, so March is missing. Bank statements are NOT in the "
                "measured test set: nothing measured describes how well they are read.",
                measured_kind=False,
            ),
        )
    )

    L = invoice(
        "PURCHASE INVOICE",
        "Ovenwise Engineers (sample)",
        CLIENT,
        "Invoice date: 3 November 2025",
        "OW-7731",
        [("Annual oven service", "£180.00"), ("VAT at 20%", "£36.00")],
        "Total GBP: £216.00",
    )
    out.append(
        (
            "purchase-invoice-ovenwise-nov-2025.pdf",
            text_pdf(L),
            key(
                "purchase_invoice",
                "Ovenwise Engineers (sample)",
                CLIENT,
                "Ovenwise Engineers (sample)",
                "2025-11-03",
                216.00,
                "Dated before the quarter: it must not count.",
                issue="wrong_period",
            ),
        )
    )

    L = invoice(
        "PURCHASE INVOICE",
        "Roadline Vans (sample)",
        "Harbour Lane Bistro Ltd",
        "Invoice date: 9 March 2026",
        "RV-0412",
        [("Van hire, 2 days", "£120.00"), ("VAT at 20%", "£24.00")],
        "Total GBP: £144.00",
    )
    out.append(
        (
            "purchase-invoice-roadline-vans.pdf",
            text_pdf(L),
            key(
                "purchase_invoice",
                "Roadline Vans (sample)",
                "Harbour Lane Bistro Ltd",
                "Roadline Vans (sample)",
                "2026-03-09",
                144.00,
                "Billed to a different business (a bistro with a similar name): it must not count.",
                issue="wrong_client",
            ),
        )
    )

    L = invoice(
        "PURCHASE INVOICE",
        "Hollins Farm Eggs (sample)",
        CLIENT,
        "Invoice date: 04/02/26",
        "HF-0391",
        [("Free-range eggs, 30 trays", "£96.00")],
        "Total GBP: £96.00",
        vat=False,
    )
    out.append(
        (
            "purchase-invoice-hollins-eggs.pdf",
            text_pdf(L),
            key(
                "purchase_invoice",
                "Hollins Farm Eggs (sample)",
                CLIENT,
                "Hollins Farm Eggs (sample)",
                "2026-02-04",
                96.00,
                "The date 04/02/26 reads two ways: 4 February 2026 (UK order, inside the quarter) or 2 April 2026 (US order, outside it). A person decides.",
                issue="ambiguous_date",
            ),
        )
    )

    out.append(
        ("supplier-order-form.docx", docx(), key(None, None, None, None, None, None, "A Word file: the intake checks refuse it unread.", expect_refused=True))
    )

    L = ["Cinema tickets x2 - Riverside Screen (sample)", "Personal outing, not a business expense"]
    out.append(
        (
            "cinema-tickets-photo.png",
            png(photo(r, L)),
            key(
                "other",
                None,
                None,
                "Riverside Screen",
                None,
                None,
                "Not a business document. Its counterparty is the business it names, without the (sample) tag, by the 12 Oct 2026 labelling ruling "
                "for the measured set's junk documents (evals/m4/runs/..20261012T130040Z/LABEL_CORRECTION.md).",
                issue="not_a_business_doc",
            ),
        )
    )
    return out


def build(out: pathlib.Path) -> list[str]:
    (out / "input").mkdir(parents=True, exist_ok=True)
    for old in (out / "input").iterdir():
        old.unlink()
    answers, names = {}, []
    for name, data, k in pack():
        (out / "input" / name).write_bytes(data)
        answers[name] = k
        names.append(name)
    (out / "checklist.yaml").write_text(CHECKLIST, encoding="utf-8")
    (out / "answer_key.json").write_text(
        json.dumps(
            {
                "note": "What each made-up document shows, by construction (scripts/build_firm_demo_pack.py). "
                "Dates are ISO; totals are pounds; null means the document does not show it.",
                "client": CLIENT,
                "documents": answers,
            },
            indent=1,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return names


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out = pathlib.Path(argv[0]) if argv else DEFAULT_OUT
    for n in build(out):
        print(f"input/{n}")
    print("checklist.yaml\nanswer_key.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
