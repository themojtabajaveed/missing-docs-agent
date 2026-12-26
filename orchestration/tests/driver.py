"""The caller's side of the neutral interface: one driver, two engines.

The driver does only what a person or a caller would do: start a case, answer a wait, open a
hand-off, report what happened. Everything else is the engine's job."""

import os
import shutil

from approval import domain
from approval.domain import Refused
from approval.graph import GraphEngine
from approval.handrolled import Crashed, HandRolled
from approval.store import Store

JOB = "job-1"
CLIENT = "Fenwick Bakery Ltd"
PRACTICE = "Alder & Co"
EMAIL = "accounts@fenwick-bakery.example.test"


class Driver:
    def __init__(self, kind: str, path: str):
        self.kind = kind
        self.path = path
        os.makedirs(path, exist_ok=True)
        self.draft_id = None
        self._open(None)

    # ---------------------------------------------------------------- plumbing
    def _open(self, crash_at):
        self.store = Store(os.path.join(self.path, "store.db"))
        if self.store.job(JOB) is None:
            self.store.add_job(JOB, domain.synthetic_checklist(), "ck-1", EMAIL)
            self.store.add_member("reviewer", "reviewer")
            self.store.add_member("admin", "admin")
        if self.kind == "handrolled":
            self.engine = HandRolled(self.store, crash_at=crash_at)
        else:
            self.engine = GraphEngine(self.store, os.path.join(self.path, "checkpoints.db"), crash_at=crash_at)

    def restart(self, crash_at=None):
        """A new process: same storage, no memory of the last one."""
        try:
            self.store.close()
        except Exception:
            pass
        self._open(crash_at)
        if self.draft_id is None:
            latest = self.store.latest_draft(JOB)
            self.draft_id = latest["id"] if latest else None

    # ---------------------------------------------------------------- the flow
    def start(self):
        try:
            out = self.engine.start(job_id=JOB, client_name=CLIENT, practice_name=PRACTICE)
        except Refused as exc:
            assert exc.code == "already_opened", exc.code
            out = None
        latest = self.store.latest_draft(JOB)
        self.draft_id = latest["id"]
        return out

    def send(self, intent: dict, draft_id: str | None = None):
        did = draft_id or self.draft_id
        if self.kind == "handrolled":
            try:
                out = self.engine.send(did, intent)
                return {"refused": None, "view": self.view(did), "raw": out}
            except Refused as exc:
                return {"refused": exc.code, "message": str(exc), "view": self.view(did), "raw": None}
        out = self.engine.send(did, intent)
        if out.get("refused"):
            return {"refused": out["refused"], "message": out.get("message"), "view": self.view(did), "raw": out}
        values = out.get("values") or {}
        refused = (values.get("intent") or {}).get("_refused")
        return {"refused": refused, "view": self.view(did), "raw": out, "error": out.get("error"), "next": out.get("next")}

    def approve(self, by="reviewer", read_back="same", draft_id=None):
        v = self.view(draft_id or self.draft_id)
        rb = v["message_sha256"] if read_back == "same" else read_back
        return self.send(
            {"kind": "decision", "action": "approve", "read_back": rb, "checklist_version": v["checklist_version"], "by": by},
            draft_id,
        )

    def reject(self, reason="not our client", by="reviewer", draft_id=None):
        v = self.view(draft_id or self.draft_id)
        return self.send(
            {"kind": "decision", "action": "reject", "read_back": v["message_sha256"], "checklist_version": v["checklist_version"], "by": by, "reason": reason},
            draft_id,
        )

    def edit(self, body_suffix="\nMany thanks for your help.", by="reviewer", draft_id=None):
        v = self.view(draft_id or self.draft_id)
        out = self.send({"kind": "decision", "action": "edit", "by": by, "subject": v["subject"], "body": v["body"] + body_suffix}, draft_id)
        latest = self.store.latest_draft(JOB)
        self.draft_id = latest["id"]
        return out

    def handoff(self, kind="gmail", draft_id=None):
        return self.send({"kind": "handoff", "handoff": kind}, draft_id)

    def report(self, kind="sent_unchanged", note=None, draft_id=None):
        return self.send({"kind": "report", "report": kind, "note": note}, draft_id)

    def view(self, draft_id=None):
        return domain.view(self.store, draft_id or self.draft_id)

    def decisions(self):
        return self.store.db.execute("SELECT count(*) FROM decisions").fetchone()[0]

    def state(self):
        """The whole observable state, for comparing two runs."""
        rows = self.store.db.execute("SELECT job_id, version, message_sha256, origin FROM drafts ORDER BY version").fetchall()
        return {
            "drafts": [tuple(r) for r in rows],
            "decisions": self.store.db.execute("SELECT action, message_sha256, created_by FROM decisions ORDER BY created_at").fetchall(),
            "handoffs": self.store.db.execute("SELECT kind, message_sha256 FROM handoffs ORDER BY id").fetchall(),
            "reports": self.store.db.execute("SELECT kind, note FROM reports ORDER BY id").fetchall(),
        }
