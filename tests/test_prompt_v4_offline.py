"""Prompt v4, offline: what tests without a model can honestly enforce, and nothing more.

Proves:
  (a) the prompt contract: PROMPT_VERSION is "v4", the system text carries the client-perspective doc_type rule word for word, the rule names
      only types in the vocabulary, and the prompt hash is the one this change documents (approvals bind to it);
  (b) input/output handling: a reply whose doc_type is purchase_invoice, sent by the stand-in provider in tests/fake_provider.py over a
      real loopback socket and read by the real Gemini adapter, parses through extraction.schema and verifies through extraction.verify
      unchanged, with every evidence quote checked against the page text; and the request that carried it had the v4 rule in it.

Does NOT prove, and must not be read as proving: that any real model follows the rule. The stand-in is not a model. Every doc_type below is
written by the test itself, and the last test shows the same pipeline accepts sales_invoice just as readily: classification is the model's,
and only a live evaluation can measure it (see the approval gate, which refuses the v3 report under v4: tests/test_demo_modes.py)."""
import datetime as dt, hashlib, json
import pytest
from extraction import prompt, providers, schema, verify
from extraction.providers import Document, ModelConfig
from fake_provider import FakeProvider

RULE = ("doc_type is from the client's point of view: a document billed TO the client by another business is a purchase_invoice "
        "or purchase_receipt; a sales_invoice is one the client itself issued to its customer")
V4_SHA256 = "873cd79d13d9ae9c9eb258a05b9769b9db23b4c4f06de11cde9e6a311b7d70ba"
CFG = ModelConfig("cfg-fake", "gemini", "gemini-3.5-flash-lite", "TEST_GEMINI_KEY", supports_pdf=True, supports_images=True)
TODAY = dt.date(2026, 11, 27)
# a made-up supplier invoice billed TO the client: the case the rule is about
PAGES = ["ACME SUPPLIES LTD\nInvoice date: 14 February 2026\nBilled to: Harbour Lane Bistro Ltd\nTotal due: £40.00"]


def flat(text: str) -> str: return " ".join(text.split())


def strings(o):
    """Every string value in a parsed JSON request body (the system instruction is one of them)."""
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)


# ------------------------------------------------------------------------------------------------ (a) the prompt contract
def test_prompt_v4_is_the_version_and_carries_the_client_perspective_rule():
    """Proves the text sent to every model is v4 and contains the rule exactly once, word for word (line breaks and indentation aside)."""
    assert prompt.PROMPT_VERSION == "v4"
    assert flat(prompt.SYSTEM).count(RULE) == 1, "the client-perspective doc_type rule is missing or altered"


def test_the_rule_names_only_types_in_the_vocabulary():
    """Proves the rule cannot steer a model towards a doc_type that schema.parse would then reject."""
    for t in ("purchase_invoice", "purchase_receipt", "sales_invoice"):
        assert t in prompt.DOC_TYPES and t in RULE


def test_the_prompt_hash_is_the_documented_v4_hash():
    """Proves any further edit to the prompt is deliberate: approvals bind to this hash (worker.py, ops.py), so changing the prompt means a new
    approval run, and this pin makes that visible in review."""
    assert prompt.PROMPT_SHA256 == hashlib.sha256(prompt.SYSTEM.encode("utf-8")).hexdigest() == V4_SHA256


# ------------------------------------------------------------------------------------------------ (b) input/output handling
def scripted_reply(doc_type: str) -> str:
    """A well-formed v3-schema reply, written by this test (not chosen by any model), quoting the page verbatim."""
    q = lambda line: {"text": line.split(": ", 1)[-1], "page": 1, "quote": line}
    return json.dumps({"doc_type": doc_type,
                       "fields": {"document_date": q("Invoice date: 14 February 2026"), "total": q("Total due: £40.00"),
                                  "counterparty": {"text": "ACME SUPPLIES LTD", "page": 1, "quote": "ACME SUPPLIES LTD"},
                                  "addressed_to": q("Billed to: Harbour Lane Bistro Ltd"), "period_start": None, "period_end": None},
                       "vat_number_present": None, "confidence": {"document_date": 0.9, "total": 0.9, "counterparty": 0.9, "addressed_to": 0.9}})


def through_the_real_path(doc_type: str):
    """Stand-in provider on 127.0.0.1 -> real Gemini adapter -> real schema.parse -> real verify.check. Returns (call, verified, request body)."""
    with FakeProvider() as fake:
        fake.script = [("reply", scripted_reply(doc_type))]
        a = providers.adapter(CFG, {"TEST_GEMINI_KEY": "test-key-not-a-real-key", "MDA_PROVIDER_URL_GEMINI": fake.url})
        try: res = a.call(prompt.SYSTEM, prompt.frame(PAGES), Document(PAGES, None, None, len(PAGES)), 10.0)
        finally: a.close()
        body = fake.requests[-1]["body"]
    assert res.outcome == "ok", res
    p = schema.parse(res.reply, len(PAGES))
    assert p.error is None, p
    return res, verify.check(p.reply, PAGES, TODAY), body


def test_a_purchase_invoice_reply_parses_and_verifies_through_the_real_code():
    """Proves the plumbing: a purchase_invoice reply survives the adapter, the strict schema and evidence verification unchanged; every field
    is verified against the page text; and the request carried the v4 rule. Does not prove a model would choose purchase_invoice."""
    _, v, body = through_the_real_path("purchase_invoice")
    assert v.state == "extracted" and v.doc_type == "purchase_invoice" and v.flags == ()
    found = {c.name: c for c in v.candidates}
    assert all(found[n].status == "verified" and found[n].evidence_verified for n in ("document_date", "total", "counterparty", "addressed_to"))
    assert found["addressed_to"].value_text == "Harbour Lane Bistro Ltd" and str(found["total"].value_amount) == "40.00"
    assert any(RULE in flat(s) for s in strings(body)), "the request sent to the provider did not carry the v4 rule"


@pytest.mark.parametrize("doc_type", ["purchase_invoice", "sales_invoice"])
def test_the_offline_pipeline_does_not_enforce_the_rule_it_passes_either_classification(doc_type):
    """Proves the limit of offline testing, on purpose: the same supplier invoice with a scripted sales_invoice verifies just as cleanly.
    Schema and verification check evidence, not the model's judgement, so the rule can only be measured by a live evaluation."""
    _, v, _ = through_the_real_path(doc_type)
    assert v.state == "extracted" and v.doc_type == doc_type
