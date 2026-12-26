"""The rules of the approval step. They are the product's own rules: the message hash and the
staleness reasons are imported from src/drafts/compose.py rather than rewritten, so a rule
change in the product changes both versions here. What each orchestrator owns is the order
of steps, where the case waits, and how it resumes."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from drafts.compose import STALE_TEXT, compose, message_sha256, staleness  # noqa: E402,F401


class Crashed(RuntimeError):
    """The process died at a named step boundary. One class, so a test can catch either engine."""


class Refused(Exception):
    """A refusal changes nothing (I12). `code` is the machine-readable reason."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


def require(ok, code: str, message: str = "") -> None:
    if not ok:
        raise Refused(code, message)


def draft_status(draft: dict, latest_version: int, decision: dict | None, stale: list[str]) -> str:
    """The status a draft version is in, derived on every read and never stored (I6)."""
    if decision and decision["action"] == "reject":
        return "rejected"
    if decision and not stale:
        return "approved"
    if decision:
        return "approval_stale"
    if draft["version"] != latest_version:
        return "superseded"
    return "awaiting_approval"


def synthetic_checklist() -> dict:
    """A made-up VAT-quarter checklist in the shape the engine returns. No client data.

    Item keys and requests follow src/requirements/templates/vat_quarterly.yaml; the state
    is set so one item is already complete, which is what a real case looks like."""
    return {
        "period": {"text": "VAT quarter 1 January to 31 March 2026"},
        "items": [
            {
                "key": "bank_statements",
                "label": "Bank statements",
                "request": "your business bank statements for January to March",
                "severity": "blocker",
                "state": "missing",
                "reasons": [],
            },
            {
                "key": "sales_invoices",
                "label": "Sales invoices",
                "request": "copies of the sales invoices you issued",
                "severity": "blocker",
                "state": "missing",
                "reasons": [],
            },
            {
                "key": "purchase_invoices",
                "label": "Purchase invoices",
                "request": "purchase invoices from your suppliers",
                "severity": "warning",
                "state": "missing",
                "reasons": [],
            },
            {
                "key": "expense_receipts",
                "label": "Expense receipts",
                "request": "receipts for your business expenses",
                "severity": "warning",
                "state": "complete",
                "reasons": [],
            },
        ],
    }


def new_message(checklist: dict, client_name: str, practice_name: str, recipient: str) -> dict:
    """The product's own composer: the draft text is not invented here."""
    try:
        return compose(checklist, client_name, practice_name, recipient)
    except ValueError as exc:  # nothing missing
        raise Refused("nothing_to_request", "Nothing on the checklist is missing.") from exc


def view(store, draft_id: str) -> dict:
    """Everything a caller may see about one draft version. Both engines return this, so the
    same assertions run against either (D1)."""
    d = store.draft(draft_id)
    require(d is not None, "not_found")
    job = store.job(d["job_id"])
    latest = store.latest_version(d["job_id"])
    dec = store.decision(draft_id)
    role = store.role(dec["created_by"]) if dec else None
    pol = store.policy(d["job_id"])
    stale = (
        staleness(d, latest, dec, job["checklist_version"], job["contact_email"], role, four_eyes_since=pol["four_eyes_since"])
        if dec and dec["action"] == "approve"
        else []
    )
    return {
        "draft_id": d["id"],
        "job_id": d["job_id"],
        "version": d["version"],
        "latest_version": latest,
        "origin": d["origin"],
        "recipient": d["recipient"],
        "subject": d["subject"],
        "body": d["body"],
        "message_sha256": d["message_sha256"],
        "checklist_version": d["checklist_version"],
        "current_checklist_version": job["checklist_version"],
        "status": draft_status(d, latest, dec, stale),
        "stale_reasons": stale,
        "stale_text": [STALE_TEXT[s] for s in stale],
        "decision": None
        if dec is None
        else {"action": dec["action"], "by": dec["created_by"], "message_sha256": dec["message_sha256"], "reason": dec["reason"]},
        "handoffs": len(store.handoffs(draft_id)),
        "reports": [{"kind": r["kind"], "note": r["note"]} for r in store.reports(draft_id)],
    }


def open_case(store, *, job_id: str, client_name: str, practice_name: str, by: str = "system") -> dict:
    """Create the first draft version for a job from the job's current checklist."""
    job = store.job(job_id)
    require(job is not None, "not_found")
    require(store.latest_version(job_id) == 0, "already_opened")
    require(bool(job["contact_email"]), "no_contact_email")
    msg = new_message(store.checklist(job_id), client_name, practice_name, job["contact_email"])
    d = store.insert_draft(
        job_id=job_id,
        version=1,
        based_on=None,
        checklist_version=job["checklist_version"],
        recipient=msg["recipient"],
        subject=msg["subject"],
        body=msg["body"],
        origin="generated",
        created_by=by,
    )
    return view(store, d["id"])


def apply_decision(store, draft_id: str, *, action: str, read_back: str | None, checklist_version: str | None, by: str, subject: str | None = None, body: str | None = None, reason: str | None = None) -> dict:
    """Approve, reject or edit one draft version. Every rule here is one of the invariants."""
    d = store.draft(draft_id)
    require(d is not None, "not_found")
    job = store.job(d["job_id"])

    if action == "edit":
        require(subject is not None and body is not None, "nothing_to_edit")
        require(d["version"] == store.latest_version(d["job_id"]), "edit_only_the_latest")  # I1/I3
        new = store.insert_draft(
            job_id=d["job_id"],
            version=d["version"] + 1,
            based_on=d["id"],
            checklist_version=d["checklist_version"],
            recipient=d["recipient"],  # an edit never changes the recipient
            subject=subject,
            body=body,
            origin="edited",
            created_by=by,
        )
        return view(store, new["id"])

    require(action in ("approve", "reject"), "unknown_action")
    require(read_back is not None, "no_read_back", "Approve the message you actually read.")  # I4/F6
    require(read_back == d["message_sha256"], "message_changed", "This is not the message you read. Reload the draft.")  # I4
    require(checklist_version == job["checklist_version"], "checklist_changed", "The checklist changed since this draft was made.")  # I9
    require(d["version"] == store.latest_version(d["job_id"]), "older_version", "Only the latest draft can be decided.")  # I3

    if action == "reject":
        require(bool(reason and reason.strip()), "reason_required")
        _record(store, d, action="reject", by=by, reason=reason)
        return view(store, draft_id)

    require(job["contact_email"] == d["recipient"], "contact_changed", "The client's contact address changed. Make a new draft.")
    pol = store.policy(d["job_id"])
    if pol["four_eyes"] and d["created_by"] == by:
        raise Refused("four_eyes_required", "This practice requires a second person to approve.")
    _record(store, d, action="approve", by=by)
    return view(store, draft_id)


def _record(store, draft: dict, *, action: str, by: str, reason: str | None = None) -> None:
    """One decision per version (I2), and an identical retry is a replay, not a second decision.

    The replay case exists because a caller that never saw the first answer will ask again.
    A different person, or a different message, is refused."""
    existing = store.decision(draft["id"])
    if existing is not None:
        same = existing["action"] == action and existing["created_by"] == by and existing["message_sha256"] == draft["message_sha256"]
        if same:
            return
        raise Refused("already_decided", "This draft version already has a decision.")
    store.insert_decision(
        draft_id=draft["id"],
        action=action,
        message_sha256=draft["message_sha256"],
        recipient=draft["recipient"],
        checklist_version=draft["checklist_version"],
        reason=reason,
        created_by=by,
    )


def apply_handoff(store, draft_id: str, *, kind: str) -> dict:
    """Hand a still-valid approval to a person. Nothing is sent (I7)."""
    require(kind in ("gmail", "mailto", "text"), "unknown_kind")
    v = view(store, draft_id)
    require(v["status"] == "approved", "not_handoffable", " ".join(v["stale_text"]) or "Approve the latest draft first.")
    require(v["decision"] is not None and v["decision"]["message_sha256"] == v["message_sha256"], "message_changed")
    same = [h for h in store.handoffs(draft_id) if h["kind"] == kind and h["message_sha256"] == v["message_sha256"]]
    if not same:  # a retried hand-off is the same hand-off, not a second one
        store.insert_handoff(draft_id=draft_id, kind=kind, message_sha256=v["message_sha256"])
    return {"kind": kind, "message_sha256": v["message_sha256"], "opened_count": len(store.handoffs(draft_id)), "sent_by_system": False}


def apply_report(store, draft_id: str, *, kind: str, note: str | None = None) -> dict:
    """What the person says happened after the hand-off (I8)."""
    require(kind in ("sent_unchanged", "sent_changed", "not_sent", "not_delivered"), "unknown_kind")
    dec = store.decision(draft_id)
    require(dec is not None and dec["action"] == "approve", "not_approved")
    require(bool(store.handoffs(draft_id)), "not_handed_off")
    prior = store.reports(draft_id)
    kinds = [r["kind"] for r in prior]
    if prior and prior[-1]["kind"] == kind and (prior[-1]["note"] or None) == (note or None):
        return view(store, draft_id)  # the same report, said twice
    if kind == "not_delivered":
        require("not_delivered" not in kinds, "already_reported")
    else:
        n = len([k for k in kinds if k != "not_delivered"])
        require(n < 2, "already_reported")
        require(n == 0 or bool(note), "correction_needs_a_note")
    store.insert_report(draft_id=draft_id, kind=kind, note=note)
    return view(store, draft_id)


# ---------------------------------------------------------------------------------------------
# The contract between a caller and a case: a case waits at exactly one step, and an intent
# that does not belong to that step is refused, with the step it is actually waiting at named.
# A refusal changes nothing. A replay of an effect that is already recorded is not a new
# intent: a caller that never saw the first answer must be able to ask again safely.

LEGAL = {
    "decision": {"decision", "edit"},   # approve, reject, or change the words
    "handoff": {"handoff", "edit"},     # send it, or change the words and go back
    "report": {"report"},               # what the person says happened
}


def intent_step(intent: dict) -> str:
    if intent.get("kind") == "handoff":
        return "handoff"
    if intent.get("kind") == "report":
        return "report"
    return "edit" if intent.get("action") == "edit" else "decision"


def pending_step(store, job_id: str) -> str | None:
    """Where the case is waiting, derived from its own state."""
    latest = store.latest_draft(job_id)
    if latest is None:
        return None
    if store.reports(latest["id"]):
        return None
    if store.handoffs(latest["id"]):
        return "report"
    status = view(store, latest["id"])["status"]
    if status in ("awaiting_approval", "approval_stale"):
        return "decision"
    if status == "approved":
        return "handoff"
    return None


def is_replay(store, draft_id: str, intent: dict) -> bool:
    step = intent_step(intent)
    if step == "decision":
        dec = store.decision(draft_id)
        return bool(
            dec
            and dec["action"] == intent.get("action")
            and dec["created_by"] == intent.get("by", "reviewer")
            and dec["message_sha256"] == (intent.get("read_back") or "")
        )
    if step == "handoff":
        d = store.draft(draft_id)
        return d is not None and any(h["kind"] == intent.get("handoff") and h["message_sha256"] == d["message_sha256"] for h in store.handoffs(draft_id))
    if step == "report":
        prior = store.reports(draft_id)
        return bool(prior and prior[-1]["kind"] == intent.get("report") and (prior[-1]["note"] or None) == (intent.get("note") or None))
    return False


def check_intent(store, draft_id: str, intent: dict) -> str:
    """'replay' if this effect is already recorded, otherwise the step the case is waiting at.
    Raises Refused for an intent that does not belong here."""
    d = store.draft(draft_id)
    require(d is not None, "not_found")
    if is_replay(store, draft_id, intent):
        return "replay"
    latest = store.latest_draft(d["job_id"])
    if latest["id"] != draft_id:
        raise Refused(
            "not_the_latest_draft",
            f"this case has moved on to version {latest['version']}; version {d['version']} is {view(store, draft_id)['status']}",
        )
    waiting = pending_step(store, d["job_id"])
    if intent_step(intent) not in LEGAL.get(waiting, set()):
        raise Refused("not_the_pending_step", f"this case is waiting at {waiting!r}, not {intent_step(intent)!r}")
    return waiting
