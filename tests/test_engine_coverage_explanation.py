"""The explanation of a missing bank-statement item when a statement is waiting for a person (a product defect the firm demonstration found).

Before: with a January to February statement received and not yet accepted, the explanation said "Not covered: 1 January 2026 to 31 March
2026", while the state and the chase both (rightly) asked only for March. It now names what nothing received covers and what the waiting
statement covers. State, gaps, nothing_received_for and the request are unchanged; only the sentence is."""
import datetime as dt, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from requirements import engine as E, template as T                      # noqa: E402
from requirements.periods import Range                                    # noqa: E402

CLIENT = "Harbour Lane Bakery Ltd"
D = dt.date


def statement(start: D, end: D, i: str = "d1") -> E.Document:
    f = lambda **kw: E.Field("verified", **kw)
    return E.Document(i, f"statement-{i}.pdf", "clean", "extracted", "bank_statement",
                      {"addressed_to": f(text=CLIENT), "period_start": f(date=start), "period_end": f(date=end), "document_date": f(date=end)}, None)


def bank_item(docs) -> dict:
    job = E.Job(Range(D(2026, 1, 1), D(2026, 3, 31)), (CLIENT,),
                {"bank_accounts": ["Main current account"], "issued_credit_notes": False, "vat_scheme": "standard"}, tuple(docs))
    return next(i for i in E.evaluate(T.builtins()["vat_quarterly"], job)["items"] if i["key"].startswith("bank_statements"))


def test_a_waiting_statement_and_a_missing_month_are_said_apart():
    it = bank_item([statement(D(2026, 1, 1), D(2026, 2, 28))])
    assert it["explanation"].startswith("Nothing has been received for 1 to 31 March 2026. 1 January to 28 February 2026 is covered by a "
                                        "statement waiting for a person to check it.")
    assert "Not covered: 1 January 2026 to 31 March 2026" not in it["explanation"]
    assert "A statement that may fill the gap is waiting" not in it["explanation"]           # said once, with its dates


def test_only_the_sentence_changed():
    it = bank_item([statement(D(2026, 1, 1), D(2026, 2, 28))])
    assert it["state"] == "missing"
    assert it["gaps"] == [{"start": "2026-01-01", "end": "2026-03-31"}]                        # against accepted statements: none yet
    assert it["nothing_received_for"] == [{"start": "2026-03-01", "end": "2026-03-31"}]
    assert "1 March 2026 to 31 March 2026" in it["request"]
    assert {"statements_awaiting_review", "partial_coverage"} <= set(it["reasons"])


def test_with_nothing_received_the_old_sentence_stands():
    it = bank_item([])
    assert "Not covered: 1 January 2026 to 31 March 2026." in it["explanation"]


def test_two_waiting_statements_are_both_named():
    it = bank_item([statement(D(2026, 1, 1), D(2026, 1, 31), "d1"), statement(D(2026, 3, 1), D(2026, 3, 31), "d2")])
    assert it["explanation"].startswith("Nothing has been received for 1 to 28 February 2026. 1 to 31 January 2026; 1 to 31 March 2026 are "
                                        "covered by statements waiting for a person to check them.")
