"""The old way: every step is a call that validates, writes once and returns what the person
sees next. Nothing waits inside a process; the case is a row, and the next call picks it up.
This is the shape the product has today, with the HTTP layer and the Postgres client removed."""

from __future__ import annotations

from . import domain


from .domain import Crashed  # noqa: F401  (one class for both engines)

class HandRolled:
    def __init__(self, store, crash_at: str | None = None):
        self.store = store
        self.crash_at = crash_at

    def _crash(self, label: str) -> None:
        if self.crash_at == label:
            raise Crashed(label)

    # the caller's side of the interface
    def start(self, *, job_id: str, client_name: str, practice_name: str) -> dict:
        v = domain.open_case(self.store, job_id=job_id, client_name=client_name, practice_name=practice_name)
        self._crash("after_draft_created")
        return v

    def send(self, draft_id: str, intent: dict) -> dict:
        """One step of the flow, chosen by what the person did."""
        domain.check_intent(self.store, draft_id, intent)  # refused with the step it is waiting at
        kind = intent.get("kind", "decision")
        if kind == "decision":
            v = domain.apply_decision(
                self.store,
                draft_id,
                action=intent["action"],
                read_back=intent.get("read_back"),
                checklist_version=intent.get("checklist_version"),
                by=intent.get("by", "reviewer"),
                subject=intent.get("subject"),
                body=intent.get("body"),
                reason=intent.get("reason"),
            )
            self._crash("after_decision_recorded" if intent["action"] != "edit" else "after_edit_created")
            return v
        if kind == "handoff":
            out = domain.apply_handoff(self.store, draft_id, kind=intent["handoff"])
            self._crash("after_handoff_recorded")
            return {**domain.view(self.store, draft_id), "handoff": out}
        if kind == "report":
            v = domain.apply_report(self.store, draft_id, kind=intent["report"], note=intent.get("note"))
            self._crash("after_report_recorded")
            return v
        raise domain.Refused("unknown_intent")

    def pending_kind(self, draft_id: str) -> str:
        st = domain.view(self.store, draft_id)["status"]
        return {"awaiting_approval": "decision", "approved": "handoff", "rejected": "done", "superseded": "done", "approval_stale": "decision"}[st]

    def view(self, draft_id: str) -> dict:
        return domain.view(self.store, draft_id)

    def pending(self, job_id: str) -> list[dict]:
        """What is waiting on a person, the way the review queue's lanes see it."""
        out = []
        latest = self.store.latest_draft(job_id)
        if latest is None:
            return out
        v = domain.view(self.store, latest["id"])
        if v["status"] == "awaiting_approval":
            out.append({"draft_id": v["draft_id"], "lane": "needs_decision", "version": v["version"]})
        elif v["status"] == "approved":
            out.append({"draft_id": v["draft_id"], "lane": "ready_to_send", "version": v["version"]})
        elif v["status"] == "approval_stale":
            out.append({"draft_id": v["draft_id"], "lane": "needs_decision", "version": v["version"], "why": v["stale_reasons"]})
        return out
