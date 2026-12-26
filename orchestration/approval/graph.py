"""The same flow as a LangGraph graph.

The case is a thread. Each wait is an interrupt, and each answer resumes the thread from its
last checkpoint. That is what the product has to fake with a row and a re-read: here the
wait is part of the graph, and a process that dies comes back to the same step.

Nodes call the same rule functions as the hand-rolled engine (approval.domain). What the
framework owns is the checkpoint after every step and the resume; what it does not own is
noted in README.md."""

from __future__ import annotations

import sqlite3
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from . import domain
from .domain import Refused


from .domain import Crashed  # noqa: F401  (one class for both engines)

class CaseState(TypedDict, total=False):
    job_id: str
    client_name: str
    practice_name: str
    draft_id: str
    intent: dict
    refusals: list
    log: list


def _seen(v: dict) -> dict:
    """What the person is shown. The body is included because the approval binds the words."""
    return {k: v[k] for k in ("draft_id", "version", "message_sha256", "recipient", "subject", "body", "status", "stale_reasons")}


class GraphEngine:
    def __init__(self, store, checkpoint_path: str, crash_at: str | None = None, variant: str = "v1"):
        self.store = store
        self.crash_at = crash_at
        self.conn = sqlite3.connect(checkpoint_path, check_same_thread=False, timeout=30.0)
        self.graph = self.build(variant)

    # ------------------------------------------------------------------ the graph
    def build(self, variant: str = "v1"):
        review_node = "review" if variant == "v1" else "review_v2"
        g = StateGraph(CaseState)
        g.add_node("open", self._open)
        g.add_node(review_node, self._review)
        g.add_node("decide", self._decide)
        g.add_node("handoff", self._handoff)
        g.add_node("report", self._report)
        g.add_edge(START, "open")
        g.add_edge("open", review_node)
        g.add_conditional_edges(review_node, lambda s: "decide", {"decide": "decide"})
        g.add_conditional_edges(
            "decide",
            self._after_decide,
            {"review": review_node, "handoff": "handoff", "end": END},
        )
        g.add_conditional_edges("handoff", self._after_handoff, {"report": "report", "review": review_node, "end": END})
        g.add_edge("report", END)
        return g.compile(checkpointer=SqliteSaver(self.conn))

    def _crash(self, label: str) -> None:
        if self.crash_at == label:
            raise Crashed(label)

    def _open(self, s: CaseState) -> dict:
        if s.get("draft_id"):
            return {}
        try:
            v = domain.open_case(self.store, job_id=s["job_id"], client_name=s["client_name"], practice_name=s["practice_name"])
        except Refused as exc:
            if exc.code != "already_opened":
                raise
            # the step landed before the crash: pick the case up where it actually is
            v = domain.view(self.store, self.store.latest_draft(s["job_id"])["id"])
        self._crash("after_draft_created")
        return {"draft_id": v["draft_id"], "log": s.get("log", []) + ["draft created"]}

    def _review(self, s: CaseState) -> dict:
        v = domain.view(self.store, s["draft_id"])
        self.store.set_pending_step(s["job_id"], "review")
        answer = interrupt({"kind": "decision", "draft": _seen(v)})
        return {"intent": answer, "log": s.get("log", []) + [f"review: {answer.get('action')}"]}

    def _decide(self, s: CaseState) -> dict:
        i = s["intent"]
        try:
            if i["action"] == "edit":
                v = domain.apply_decision(
                    self.store,
                    s["draft_id"],
                    action="edit",
                    read_back=None,
                    checklist_version=None,
                    by=i.get("by", "reviewer"),
                    subject=i["subject"],
                    body=i["body"],
                )
                self._crash("after_edit_created")
                return {"draft_id": v["draft_id"], "intent": {**i, "_result": "edited"}, "log": s.get("log", []) + ["edited: new version"]}
            domain.apply_decision(
                self.store,
                s["draft_id"],
                action=i["action"],
                read_back=i.get("read_back"),
                checklist_version=i.get("checklist_version"),
                by=i.get("by", "reviewer"),
                reason=i.get("reason"),
            )
            self._crash("after_decision_recorded")
            return {"intent": {**i, "_result": i["action"]}, "log": s.get("log", []) + [i["action"]]}
        except Refused as exc:
            return {"intent": {**i, "_refused": exc.code}, "refusals": s.get("refusals", []) + [exc.code], "log": s.get("log", []) + [f"refused: {exc.code}"]}

    def _after_decide(self, s: CaseState) -> str:
        i = s["intent"]
        if i.get("_refused") or i.get("_result") == "edited":
            return "review"
        return "end" if i.get("_result") == "reject" else "handoff"

    def _handoff(self, s: CaseState) -> dict:
        v = domain.view(self.store, s["draft_id"])
        self.store.set_pending_step(s["job_id"], "handoff")
        answer = interrupt({"kind": "handoff", "draft": _seen(v), "status": v["status"]})
        if answer.get("action") == "edit":  # a person may change the words instead of sending
            try:
                new = domain.apply_decision(
                    self.store, s["draft_id"], action="edit", read_back=None, checklist_version=None,
                    by=answer.get("by", "reviewer"), subject=answer["subject"], body=answer["body"],
                )
                self._crash("after_edit_created")
                return {"draft_id": new["draft_id"], "intent": {**answer, "_result": "edited"}, "log": s.get("log", []) + ["edited at hand-off"]}
            except Refused as exc:
                return {"intent": {**answer, "_refused": exc.code}, "refusals": s.get("refusals", []) + [exc.code]}
        try:
            out = domain.apply_handoff(self.store, s["draft_id"], kind=answer.get("handoff", "text"))
            self._crash("after_handoff_recorded")
            return {"intent": {**answer, "_handoff": out}, "log": s.get("log", []) + [f"handoff: {out['kind']}"]}
        except Refused as exc:
            return {"intent": {**answer, "_refused": exc.code}, "refusals": s.get("refusals", []) + [exc.code], "log": s.get("log", []) + [f"refused: {exc.code}"]}

    def _after_handoff(self, s: CaseState) -> str:
        if s["intent"].get("_result") == "edited":
            return "review"
        return "end" if s["intent"].get("_refused") else "report"

    def _report(self, s: CaseState) -> dict:
        self.store.set_pending_step(s["job_id"], "report")
        answer = interrupt({"kind": "report"})
        try:
            domain.apply_report(self.store, s["draft_id"], kind=answer.get("report", "sent_unchanged"), note=answer.get("note"))
            self._crash("after_report_recorded")
            return {"intent": answer, "log": s.get("log", []) + [f"report: {answer.get('report')}"]}
        except Refused as exc:
            return {"intent": {**answer, "_refused": exc.code}, "refusals": s.get("refusals", []) + [exc.code]}

    # ------------------------------------------------------------------ the caller's side
    def cfg(self, job_id: str) -> dict:
        return {"configurable": {"thread_id": job_id}}

    def start(self, *, job_id: str, client_name: str, practice_name: str) -> dict:
        st = self.graph.get_state(self.cfg(job_id))
        if st.next:  # already open and waiting: starting again is not a second case
            return {"next": list(st.next), "values": st.values}
        out = self.graph.invoke(
            {"job_id": job_id, "client_name": client_name, "practice_name": practice_name, "refusals": [], "log": []},
            self.cfg(job_id),
        )
        nxt = list(self.graph.get_state(self.cfg(job_id)).next)
        self.store.set_pending_step(job_id, nxt[0] if nxt else None)
        return {"next": nxt, "values": out}

    def send(self, draft_id: str, intent: dict) -> dict:
        job_id = self.store.draft(draft_id)["job_id"]
        try:
            domain.check_intent(self.store, draft_id, intent)
        except Refused as exc:
            return {"next": list(self.graph.get_state(self.cfg(job_id)).next), "refused": exc.code, "message": str(exc)}
        st = self.graph.get_state(self.cfg(job_id))
        if not st.next:
            waiting = self.store.pending_step(job_id)
            if waiting:
                return {"next": [], "error": f"StrandedCase: this case is waiting at {waiting!r}, which this graph no longer has"}
            return {"next": [], "values": st.values, "note": "nothing pending"}
        try:
            out = self.graph.invoke(Command(resume=intent), self.cfg(job_id))
        except Crashed:
            raise
        except Exception as exc:  # a changed graph that cannot resume says so
            return {"next": [], "error": f"{type(exc).__name__}: {exc}"}
        nxt = list(self.graph.get_state(self.cfg(job_id)).next)
        self.store.set_pending_step(job_id, nxt[0] if nxt else None)
        return {"next": nxt, "values": out}

    def view(self, draft_id: str) -> dict:
        return domain.view(self.store, draft_id)

    def pending(self, job_id: str) -> list[dict]:
        st = self.graph.get_state(self.cfg(job_id))
        out = []
        for t in st.tasks:
            v = domain.view(self.store, st.values.get("draft_id"))
            out.append({"step": t.name, "draft_id": v["draft_id"], "lane": "needs_decision" if v["status"] == "awaiting_approval" else "ready_to_send"})
        return out
