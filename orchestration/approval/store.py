"""Persistence and the database-level guards.

In the product these live in Postgres: migrations 0009 (drafts, decisions, one decision per
version, the hash the database computes) and 0011 (hand-offs, send reports). Here they are
SQLite so the port runs anywhere, but the guards are the same ones: versions move by one, an
edit cannot change the recipient, a decision binds exactly the draft it names, and one
decision per version is a uniqueness rule rather than a check in the calling code.

Both orchestrators go through this. Neither may write around it."""

from __future__ import annotations

import contextlib
import json
import sqlite3
import uuid
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  checklist TEXT NOT NULL,
  checklist_version TEXT NOT NULL,
  contact_email TEXT,
  four_eyes INTEGER NOT NULL DEFAULT 0,
  four_eyes_since TEXT
);
CREATE TABLE IF NOT EXISTS drafts (
  id TEXT PRIMARY KEY,
  job_id TEXT NOT NULL REFERENCES jobs(id),
  version INTEGER NOT NULL,
  based_on TEXT REFERENCES drafts(id),
  checklist_version TEXT NOT NULL,
  recipient TEXT NOT NULL,
  subject TEXT NOT NULL,
  body TEXT NOT NULL,
  message_sha256 TEXT NOT NULL,
  origin TEXT NOT NULL CHECK (origin IN ('generated','edited')),
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (job_id, version),
  CHECK ((origin = 'generated') = (based_on IS NULL))
);
CREATE TABLE IF NOT EXISTS decisions (
  draft_id TEXT PRIMARY KEY REFERENCES drafts(id),      -- one decision per draft version
  job_id TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('approve','reject')),
  message_sha256 TEXT NOT NULL,
  recipient TEXT NOT NULL,
  checklist_version TEXT NOT NULL,
  reason TEXT,
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL,
  CHECK (action <> 'reject' OR reason IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS handoffs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  draft_id TEXT NOT NULL REFERENCES drafts(id),
  kind TEXT NOT NULL,
  message_sha256 TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  draft_id TEXT NOT NULL REFERENCES drafts(id),
  kind TEXT NOT NULL,
  note TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (user TEXT PRIMARY KEY, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pending_step (job_id TEXT PRIMARY KEY, step TEXT NOT NULL);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class Store:
    def __init__(self, path: str):
        self.path = path
        self.db = sqlite3.connect(path, isolation_level=None, timeout=30.0, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA busy_timeout=30000")
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    @contextlib.contextmanager
    def tx(self):
        """A write transaction that serialises against every other writer, including another
        process. This is the product's `SELECT ... FOR UPDATE` on the job's checklist."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        else:
            self.db.execute("COMMIT")

    # ------------------------------------------------------------------ reads
    def _one(self, sql, args=()):
        r = self.db.execute(sql, args).fetchone()
        return dict(r) if r is not None else None

    def job(self, job_id: str):
        return self._one("SELECT * FROM jobs WHERE id = ?", (job_id,))

    def checklist(self, job_id: str) -> dict:
        return json.loads(self.job(job_id)["checklist"])

    def draft(self, draft_id: str):
        return self._one("SELECT * FROM drafts WHERE id = ?", (draft_id,))

    def latest_version(self, job_id: str) -> int:
        r = self._one("SELECT coalesce(max(version), 0) AS v FROM drafts WHERE job_id = ?", (job_id,))
        return int(r["v"])

    def latest_draft(self, job_id: str):
        return self._one(
            "SELECT * FROM drafts WHERE job_id = ? ORDER BY version DESC LIMIT 1", (job_id,)
        )

    def decision(self, draft_id: str):
        return self._one("SELECT * FROM decisions WHERE draft_id = ?", (draft_id,))

    def handoffs(self, draft_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM handoffs WHERE draft_id = ? ORDER BY id", (draft_id,))]

    def reports(self, draft_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM reports WHERE draft_id = ? ORDER BY id", (draft_id,))]

    def role(self, user: str):
        r = self._one("SELECT role FROM members WHERE user = ?", (user,))
        return r["role"] if r else None

    def policy(self, job_id: str) -> dict:
        j = self.job(job_id)
        return {"four_eyes": bool(j["four_eyes"]), "four_eyes_since": j["four_eyes_since"]}

    # ------------------------------------------------------------------ writes
    def add_job(self, job_id: str, checklist: dict, checklist_version: str, contact_email: str | None, four_eyes: bool = False):
        with self.tx():
            self.db.execute(
                "INSERT INTO jobs (id, checklist, checklist_version, contact_email, four_eyes, four_eyes_since) VALUES (?,?,?,?,?,?)",
                (job_id, json.dumps(checklist), checklist_version, contact_email, int(four_eyes), now() if four_eyes else None),
            )

    def add_member(self, user: str, role: str):
        with self.tx():
            self.db.execute("INSERT OR REPLACE INTO members (user, role) VALUES (?,?)", (user, role))

    def insert_draft(self, *, job_id, version, based_on, checklist_version, recipient, subject, body, origin, created_by) -> dict:
        from .domain import Refused, message_sha256

        with self.tx():
            latest = self.latest_version(job_id)
            if version != latest + 1:
                raise Refused("version_conflict", f"versions move by one (latest {latest})")
            if origin == "edited":
                prev = self.draft(based_on) if based_on else None
                if prev is None or prev["version"] != latest:
                    raise Refused("edit_only_the_latest")
                if prev["recipient"] != recipient:
                    raise Refused("edit_cannot_change_recipient")
            did = str(uuid.uuid4())
            self.db.execute(
                "INSERT INTO drafts (id, job_id, version, based_on, checklist_version, recipient, subject, body, message_sha256, origin, created_by, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    did,
                    job_id,
                    version,
                    based_on,
                    checklist_version,
                    recipient,
                    subject,
                    body,
                    message_sha256(recipient, subject, body),  # the database computes it in the product
                    origin,
                    created_by,
                    now(),
                ),
            )
        return self.draft(did)

    def insert_decision(self, *, draft_id, action, message_sha256, recipient, checklist_version, reason, created_by) -> dict:
        from .domain import Refused

        with self.tx():
            d = self.draft(draft_id)
            if d is None:
                raise Refused("not_found")
            if d["version"] != self.latest_version(d["job_id"]):
                raise Refused("older_version")
            if (message_sha256, recipient, checklist_version) != (d["message_sha256"], d["recipient"], d["checklist_version"]):
                raise Refused("decision_does_not_bind_the_draft")
            try:
                self.db.execute(
                    "INSERT INTO decisions (draft_id, job_id, action, message_sha256, recipient, checklist_version, reason, created_by, created_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?)",
                    (draft_id, d["job_id"], action, message_sha256, recipient, checklist_version, reason, created_by, now()),
                )
            except sqlite3.IntegrityError as exc:
                raise Refused("already_decided", "This draft version already has a decision.") from exc
        return self.decision(draft_id)

    def insert_handoff(self, *, draft_id, kind, message_sha256) -> None:
        with self.tx():
            self.db.execute(
                "INSERT INTO handoffs (draft_id, kind, message_sha256, created_at) VALUES (?,?,?,?)",
                (draft_id, kind, message_sha256, now()),
            )

    def insert_report(self, *, draft_id, kind, note) -> None:
        with self.tx():
            self.db.execute(
                "INSERT INTO reports (draft_id, kind, note, created_at) VALUES (?,?,?,?)", (draft_id, kind, note, now())
            )

    def set_pending_step(self, job_id: str, step: str | None) -> None:
        """Which step a case is waiting at. The checkpointer knows it too, but only for the
        graph definition that wrote it; this is what a later deploy can still read."""
        with self.tx():
            if step is None:
                self.db.execute("DELETE FROM pending_step WHERE job_id = ?", (job_id,))
            else:
                self.db.execute("INSERT OR REPLACE INTO pending_step (job_id, step) VALUES (?,?)", (job_id, step))

    def pending_step(self, job_id: str):
        r = self._one("SELECT step FROM pending_step WHERE job_id = ?", (job_id,))
        return r["step"] if r else None

    # ------------------------------------------------------------------ the world moving under a draft
    def set_checklist_version(self, job_id: str, version: str) -> None:
        with self.tx():
            self.db.execute("UPDATE jobs SET checklist_version = ? WHERE id = ?", (version, job_id))

    def set_contact_email(self, job_id: str, email: str) -> None:
        with self.tx():
            self.db.execute("UPDATE jobs SET contact_email = ? WHERE id = ?", (email, job_id))

    def set_four_eyes(self, job_id: str, on: bool) -> None:
        with self.tx():
            self.db.execute(
                "UPDATE jobs SET four_eyes = ?, four_eyes_since = CASE WHEN ? THEN ? ELSE four_eyes_since END WHERE id = ?",
                (int(on), int(on), now(), job_id),
            )
