# Receipts

Evidence behind the claims in the README, captured rather than described.

## `first-run-2-failed.txt`

The pytest output from the graph engine before the intent contract existed, taken on 26 December 2026.
It is the whole run, copied from the terminal: `2 failed, 27 passed`, both failures on the graph
engine and neither on the hand-rolled one.

How it was produced, so it can be repeated: a scratch checkout of this branch with the contract
check removed from the graph's `send()` only. Nothing else changed, and the hand-rolled engine kept
the check throughout. These are the removed lines, exactly:

```python
        try:
            domain.check_intent(self.store, draft_id, intent)
        except Refused as exc:
            return {"next": list(self.graph.get_state(self.cfg(job_id)).next), "refused": exc.code, "message": str(exc)}
```

Then, from `orchestration/`:

```
python3 -m pytest tests -q
```

Environment: Python 3.10.12, langgraph 1.2.25, langgraph-checkpoint-sqlite 3.1.3, SQLite.

With the check back in place the same command gives `29 passed`; that run is not captured here
because it is the ordinary state of the branch and the test count is on the badge above.
