"""v4.1 (decision A): the type of an invoice is read from WHO ISSUED IT measured against WHO IT IS ADDRESSED TO, not from its heading alone.
The rule lives in src/requirements/direction.py; the checklist engine and the v3 evaluation path both call it. These tests pin the rule, and
that a type it changes never completes an item by itself."""

import datetime as dt

import checklist_support as C
import pytest

import validate
from evalkit import v3
from extraction import prompt
from extraction import schema as xs
from extraction import verify as xv
from requirements import direction
from requirements import engine as E

CLIENT = "Marlowe Dev Trading (SYNTHETIC)"
NAMES = [CLIENT]


@pytest.mark.parametrize(
    "typ,issuer,to,want",
    [
        ("sales_invoice", CLIENT, "Cardew Dental (SYN)", ("sales_invoice", "outgoing")),  # the client issued it to a customer
        ("purchase_invoice", CLIENT, "Cardew Dental (SYN)", ("sales_invoice", "outgoing")),  # heading said purchase; the client issued it
        ("purchase_receipt", CLIENT, "Cardew Dental (SYN)", ("purchase_receipt", "outgoing")),  # no sales receipt type: kept, direction recorded
        ("sales_invoice", "Halden Tools (SYN)", CLIENT, ("purchase_invoice", "incoming")),  # addressed to the client by a supplier
        ("purchase_invoice", "Halden Tools (SYN)", CLIENT, ("purchase_invoice", "incoming")),
        ("purchase_receipt", "Halden Tools (SYN)", CLIENT, ("purchase_receipt", "incoming")),
        ("sales_invoice", None, CLIENT, ("sales_invoice", "undetermined")),  # no issuer read: the heading stands
        ("sales_invoice", CLIENT, None, ("sales_invoice", "outgoing")),
        ("sales_invoice", CLIENT, CLIENT, ("sales_invoice", "undetermined")),  # both the client: nothing to decide on
        ("sales_invoice", "Ridgeway Plumbing Ltd (SYNTHETIC)", "Cardew Dental (SYN)", ("sales_invoice", "undetermined")),  # neither
        ("bank_statement", CLIENT, CLIENT, ("bank_statement", "not_directed")),
        ("other", CLIENT, None, ("other", "not_directed")),
        ("sales_invoice", "marlowe dev trading (synthetic)", "Cardew Dental (SYN)", ("sales_invoice", "outgoing")),  # names.matches folds case
        ("sales_invoice", "Mar1owe Dev Trading (SYNTHETIC)", CLIENT, ("purchase_invoice", "incoming")),  # OCR damage never matches: not the client
    ],
)
def test_the_rule(typ, issuer, to, want):
    assert direction.derive(typ, issuer, to, NAMES) == want


F = E.Field


def billed(i, typ, issuer, to, istatus="verified", tstatus="verified"):
    return E.Document(
        i,
        f"{i}.pdf",
        "clean",
        "extracted",
        typ,
        {"issuer": F(istatus, text=issuer), "addressed_to": F(tstatus, text=to), "document_date": F("verified", date=C.D(2026, 2, 3))},
        vat_number_present=True,
    )


def test_only_checked_readings_can_repoint_a_type():
    j = C.job([])
    assert E.type_for_matching(billed("a", "sales_invoice", "Halden Tools (SYN)", C.CLIENT), j) == ("purchase_invoice", "incoming")
    for st in ("needs_review", "absent"):
        assert E.type_for_matching(billed("a", "sales_invoice", "Halden Tools (SYN)", C.CLIENT, istatus=st), j)[0] == "sales_invoice"
        assert E.type_for_matching(billed("a", "sales_invoice", "Halden Tools (SYN)", C.CLIENT, tstatus=st), j)[0] == "sales_invoice"
    assert E.type_for_matching(billed("a", "sales_invoice", "Halden Tools (SYN)", C.CLIENT, istatus="confirmed"), j)[0] == "purchase_invoice", (
        "a person's reading counts"
    )


def test_a_repointed_document_waits_for_a_person_even_with_automatic_acceptance_on():
    """Typed sales_invoice by the model, re-pointed to purchase_invoice by its checked issuer and addressee: it is a CANDIDATE for the purchase
    invoices item, marked type_from_direction, and never accepted automatically, although every other check passes and auto-accept is on."""
    d = billed("p1", "sales_invoice", "Halden Tools (SYN)", C.CLIENT)
    same = billed("p2", "purchase_invoice", "Halden Tools (SYN)", C.CLIENT)  # the model typed it right: accepted automatically as before
    r = C.run([d, same], auto=True)
    it = next(i for i in r["items"] if i["key"] == "purchase_invoices")
    assert {e["document"] for e in it["evidence"]} == {"p2"}
    assert {c["document"]: c["problems"] for c in it["candidates"]} == {"p1": ["type_from_direction"]}
    sales = next(i for i in r["items"] if i["key"] == "sales_invoices")
    assert not sales["evidence"] and not any(c["document"] == "p1" for c in sales["candidates"]), "no longer offered as a sales invoice"


def test_a_sales_invoice_the_client_issued_stays_a_persons_call():
    """party: issuer items keep client_not_checkable: the issuer field does not loosen that guard (an owner decision, not this build's)."""
    d = billed("s1", "sales_invoice", C.CLIENT, "Cardew Dental (SYN)")
    r = C.run([d], auto=True)
    sales = next(i for i in r["items"] if i["key"] == "sales_invoices")
    assert not sales["evidence"] and {c["document"]: c["problems"] for c in sales["candidates"]} == {"s1": ["client_not_checkable"]}


def test_the_eval_issue_rule_ties_a_sales_invoice_to_the_client_by_its_issuer():
    period = ("2025-04-06", "2026-04-05")
    base = {"doc_type": "sales_invoice", "date": "2025-06-01"}
    assert validate.issues(dict(base, issuer=CLIENT, addressed_to="Cardew Dental (SYN)"), CLIENT, period) == "none"
    assert validate.issues(dict(base, issuer="Ridgeway Plumbing Ltd (SYNTHETIC)", addressed_to="Cardew Dental (SYN)"), CLIENT, period) == "wrong_client"
    assert validate.issues(dict(base, addressed_to="Cardew Dental (SYN)"), CLIENT, period) == "wrong_client", "no issuer read: the M0 rule, unchanged"
    assert validate.issues(dict(base, doc_type="purchase_invoice", issuer="Halden Tools (SYN)", addressed_to="Someone Else"), CLIENT, period) == "wrong_client"


def reply(fields, typ="sales_invoice"):
    full = dict.fromkeys(prompt.FIELDS) | fields
    return xs.parse(__import__("json").dumps({"doc_type": typ, "fields": full, "vat_number_present": None, "confidence": {}}), 1).reply


def test_the_eval_scoring_view_uses_the_same_rule_with_verified_readings_only():
    page = ["SALES INVOICE\nSupplier: Halden Tools (SYN)\nBilled to: " + CLIENT]
    q = lambda t, line: {"text": t, "page": 1, "quote": line}
    r = reply({"issuer": q("Halden Tools (SYN)", "Supplier: Halden Tools (SYN)"), "addressed_to": q(CLIENT, "Billed to: " + CLIENT)})
    v = xv.check(r, page, dt.date(2026, 12, 9))
    out = v3.to_v2(r, v, CLIENT)
    assert out["doc_type"] == "purchase_invoice" and out["issuer"] == "Halden Tools (SYN)", "addressed to the client by a supplier: incoming"
    v_pic = xv.check(r, None, dt.date(2026, 12, 9))  # a picture: nothing is verified, so the heading stands
    assert v3.to_v2(r, v_pic, CLIENT)["doc_type"] == "sales_invoice"
