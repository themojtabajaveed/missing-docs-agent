"""Lines of orchestration, and what the framework costs in milliseconds.

Run: python3 bench/measure.py
Lines: non-blank, non-comment lines, docstrings excluded. Rules (domain.py) and persistence
(store.py) are counted separately because the product keeps those in Postgres and in
src/drafts/compose.py, not in its orchestration."""

import os
import statistics
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from approval import domain  # noqa: E402
from approval.graph import GraphEngine  # noqa: E402
from approval.handrolled import HandRolled  # noqa: E402
from approval.store import Store  # noqa: E402


def count(path: str) -> int:
    n, in_doc = 0, False
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s.count('"""') == 1:
            in_doc = not in_doc
            continue
        if in_doc or not s or s.startswith("#"):
            continue
        n += 1
    return n


def lines():
    print("lines (non-blank, non-comment, no docstrings)")
    for name in ("approval/handrolled.py", "approval/graph.py", "approval/domain.py", "approval/store.py"):
        print(f"  {name:28s} {count(os.path.join(HERE, name)):4d}")
    tests = count(os.path.join(HERE, "tests/test_failures.py")) + count(os.path.join(HERE, "tests/driver.py"))
    print(f"  {'tests (both engines)':28s} {tests:4d}")


def one(kind: str, path: str) -> dict:
    store = Store(os.path.join(path, "s.db"))
    store.add_job("j", domain.synthetic_checklist(), "ck-1", "a@fenwick-bakery.example.test")
    store.add_member("reviewer", "reviewer")
    t0 = time.perf_counter()
    eng = HandRolled(store) if kind == "handrolled" else GraphEngine(store, os.path.join(path, "cp.db"))
    setup = (time.perf_counter() - t0) * 1000

    def step(fn, *a, **k):
        t = time.perf_counter()
        fn(*a, **k)
        return (time.perf_counter() - t) * 1000

    s = step(eng.start, job_id="j", client_name="Fenwick Bakery Ltd", practice_name="Alder & Co")
    did = store.latest_draft("j")["id"]
    v = domain.view(store, did)
    a = step(eng.send, did, {"kind": "decision", "action": "approve", "read_back": v["message_sha256"], "checklist_version": v["checklist_version"], "by": "reviewer"})
    h = step(eng.send, did, {"kind": "handoff", "handoff": "gmail"})
    r = step(eng.send, did, {"kind": "report", "report": "sent_unchanged"})
    store.close()
    return {"setup": setup, "start": s, "approve": a, "handoff": h, "report": r}


def times(n=60):
    out = {"handrolled": [], "graph": []}
    for kind in out:
        for _ in range(n):
            with tempfile.TemporaryDirectory() as d:
                out[kind].append(one(kind, d))
    print(f"\nmilliseconds, median of {n} runs, SQLite, warm process")
    print(f"  {'step':10s} {'hand-rolled':>12s} {'langgraph':>12s} {'delta':>9s}")
    for step in ("setup", "start", "approve", "handoff", "report"):
        a = statistics.median(x[step] for x in out["handrolled"])
        b = statistics.median(x[step] for x in out["graph"])
        print(f"  {step:10s} {a:12.2f} {b:12.2f} {b - a:+9.2f}")


if __name__ == "__main__":
    lines()
    times()
