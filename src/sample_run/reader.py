"""The sample run's label reader. NOT a model and not the product's reader: it finds plainly labelled values in a document's own text
("Invoice date: 14 February 2026", "Statement period: 1 January 2026 to 28 February 2026", "Bill to: ...") and reports them in the product's
reply shape (extraction/prompt.py, schema 4), each with the line it came from as the quote. It follows the prompt's own field meanings: the
issuer is the business on the "From" / "Supplier" line (or the bank); the counterparty is the supplier on a purchase invoice or a receipt and the
customer billed on a sales invoice, never the issuer. The reply then goes through the product's strict parser
(extraction.schema.parse) and verifier (extraction.verify.check), which decide whether each value is verified against the document's words.
A value it cannot find is null, and a document whose kind it cannot tell is "other": both go to a person. It never guesses."""

import json
import re

from extraction.prompt import FIELDS
from requirements import names

HEADINGS = (  # a line that is exactly one of these names the document's kind
    (re.compile(r"(bank )?statement( of account)?", re.I), "bank_statement"),
    (re.compile(r"sales invoice", re.I), "sales_invoice"),
    (re.compile(r"purchase invoice", re.I), "purchase_invoice"),
    (re.compile(r"(tax )?invoice", re.I), "invoice"),  # direction decided below, from who it is billed to
    (re.compile(r"(purchase )?receipt", re.I), "purchase_receipt"),
    (re.compile(r"credit note|debit note", re.I), "credit_note"),
)
LABELS = {
    "document_date": ("invoice date", "receipt date", "statement date", "credit note date", "date of issue", "date"),
    "addressed_to": ("bill to", "billed to", "invoice to", "account holder", "account name", "addressed to", "customer"),
    "issuer": ("from", "supplier", "seller", "bank", "issued by"),
    "total": ("total due", "amount due", "invoice total", "total"),
}
PERIOD_LABELS = ("statement period", "period")
RANGE = re.compile(r"^\s*(.+?)\s+(?:to|until|-)\s+(.+?)\s*$", re.I)


def _label(line: str, labels) -> str | None:
    for lab in labels:  # longest labels first within each tuple, so "invoice date" wins over "date"
        m = re.match(rf"\s*{re.escape(lab)}\s*:\s*(.+?)\s*$", line, re.I)
        if m:
            return m.group(1)
    return None


def _field(text: str, page: int, line: str) -> dict:
    return {"text": text, "page": page, "quote": line.strip()}


def read(pages: list[str], client_names) -> str:
    """A reply (JSON text) for a document with a text layer."""
    fields: dict[str, dict | None] = dict.fromkeys(FIELDS)
    kind, vat = None, None
    for p, page in enumerate(pages, start=1):
        for line in page.splitlines():
            s = line.strip()
            if not s:
                continue
            if kind is None:
                kind = next((k for rx, k in HEADINGS if rx.fullmatch(s)), None)
            if re.search(r"\bVAT (registration )?(number|no\.?|reg\.?)\b", s, re.I):
                vat = True
            for name, labels in LABELS.items():
                v = _label(s, labels)
                if v and fields[name] is None:
                    fields[name] = _field(v, p, s)
            v = _label(s, PERIOD_LABELS)
            if v and fields["period_start"] is None:
                m = RANGE.match(v)
                if m:
                    fields["period_start"], fields["period_end"] = _field(m.group(1), p, s), _field(m.group(2), p, s)
    if kind == "invoice":  # an invoice billed to the client is one it received; one it issued is a sale
        billed = fields["addressed_to"]["text"] if fields["addressed_to"] else None
        issuer = fields["issuer"]["text"] if fields["issuer"] else None
        kind = "sales_invoice" if not names.matches(billed, client_names) and names.matches(issuer, client_names) else "purchase_invoice"
    # the counterparty, as the prompt defines it: the customer billed on a sales invoice; the issuer (supplier, bank) on everything else
    fields["counterparty"] = fields["addressed_to"] if kind == "sales_invoice" else fields["issuer"]
    return json.dumps(
        {
            "doc_type": kind or "other",
            "fields": fields,
            "vat_number_present": vat if kind in ("purchase_invoice", "sales_invoice", "purchase_receipt") else None,
            "confidence": {},
        }
    )
