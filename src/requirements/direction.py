"""Which way a document points: did the client ISSUE it (outgoing) or is it ADDRESSED TO the client (incoming)? (v4.1, decision A)

The model reads a heading ('SALES INVOICE') and a type; it is never told who the client is, so it cannot know the direction. This module
decides it from two extracted names measured against the job's client names, with the same exact matching as everywhere else (names.matches:
case, '&' and 'limited' folded, never fuzzy). Pure and deterministic.

The rule, in full (and nothing else):
  only invoice kinds are directed: sales_invoice, purchase_invoice, purchase_receipt. Every other type is returned unchanged ('not_directed').
  outgoing   = the issuer matches the client AND addressed_to does not  -> sales_invoice   (a purchase_receipt is kept: there is no sales receipt type)
  incoming   = addressed_to matches the client AND an issuer is read that does not match the client  -> purchase_invoice for a document typed
               sales_invoice; purchase_invoice and purchase_receipt are kept
  otherwise  = 'undetermined' (no issuer read, no addressee read, both or neither are the client): the model's type is kept, unchanged.
The caller decides which readings count. The product passes only values checked against the document or set by a person; the evaluation passes
only values that passed the deterministic evidence check, which is what the product has before anyone reviews the document. An unchecked
reading never changes a type."""

from . import names

DIRECTED = ("sales_invoice", "purchase_invoice", "purchase_receipt")
DIRECTIONS = ("outgoing", "incoming", "undetermined", "not_directed")


def derive(doc_type: str | None, issuer: str | None, addressed_to: str | None, client_names) -> tuple[str | None, str]:
    """(the document type to use, the direction). issuer / addressed_to: the CHECKED readings, or None."""
    if doc_type not in DIRECTED:
        return doc_type, "not_directed"
    by_client = bool(issuer) and names.matches(issuer, client_names)
    to_client = bool(addressed_to) and names.matches(addressed_to, client_names)
    if by_client and not to_client:
        return ("sales_invoice" if doc_type != "purchase_receipt" else doc_type), "outgoing"
    if to_client and issuer and not by_client:
        return ("purchase_invoice" if doc_type == "sales_invoice" else doc_type), "incoming"
    return doc_type, "undetermined"
