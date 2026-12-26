# The approval step, twice

DocsDue's approval step, ported behind one interface and run two ways: the way it is written
today (a hand-rolled orchestrator where each step is a call) and as a LangGraph graph. The same
rules, the same tests, the same failures.

This is not a tour of LangGraph and it is not a rewrite of the product. It is one workflow, the
part of DocsDue that genuinely waits on a person, run against the same six failures in both
orchestrators so the comparison means something. `RULEBOOK.md` fixes the invariants and the
tests, and it was the first commit on this branch, before any framework code existed.

## What the flow is

A chase draft exists. A person reads the exact words and approves, rejects or edits them. The
approval is recorded against the SHA-256 of what they read. An approved message is handed to
that person to send from their own mailbox; the system never sends. Staff report what happened.
Edits create a new version and loop back to the person. A document arriving, a contact change or
a role change makes an approval stale and the case goes back for a new draft.

## Results

`python3 -m pytest tests -q` → 29 passed. Every test in the table below runs twice, once per engine.

| Test | Hand-rolled | LangGraph |
|---|---|---|
| F1 crash at each of the 4 step boundaries, then resume | pass | pass |
| F2 the same approval twice after a restart | pass | pass |
| F2 a second person approving the same version | pass | pass |
| F3 approving a draft edited since it was sent | pass | pass |
| F3 an approval an edit invalidated cannot be handed off | pass | pass |
| F4 two workers resuming at once | pass | pass |
| F5 a new process resumes a pending approval | pass | pass |
| F5 a changed graph definition must not drop a pending approval | pass | pass |
| F6 yes without a read-back / with another version's hash | pass | pass |
| D1 the two engines produce the same state and the same refusals | pass | pass |

One more test runs the stale rule directly, with neither orchestrator in the way, so the rule
holds even if both engines shared the same mistake: an approval whose contact changed after the
person read it cannot be handed off, even when it is the latest draft.

The first run did not look like this. Two tests failed for the LangGraph engine, both for one
reason: the graph was reading an answer as the reply to whichever step happened to be waiting,
so an intent meant for one step could land on another. The fix was a contract, not a test
change: a case waits at exactly one step, and an intent that does not belong to that step is
refused with the step the case is actually waiting at named. The hand-rolled engine already
behaved that way by accident of its rules; now both engines state it, and both are tested for it.
That first run is kept as output rather than described: `receipts/first-run-2-failed.txt` is the
terminal, with the exact lines that were removed to produce it in `receipts/README.md`.
`RUNLOG.md` records what changed and why.

## Lines

| File | Lines | Whose |
|---|---|---|
| `approval/handrolled.py` | 60 | the old orchestrator: validate, write, return |
| `approval/graph.py` | 174 | the LangGraph orchestrator |
| `approval/domain.py` | 262 | shared rules, the product's own hash and staleness, plus the intent contract |
| `approval/store.py` | 148 | shared persistence and the database guards the product keeps in Postgres |
| tests + driver | 263 | the same tests for both |

The graph is 114 lines longer for this flow, and most of that is work the framework made
necessary rather than work it did: recording which step a case is waiting at so a later deploy can
still find it, and making every write inside a node recognise its own replay.

Framework cost, measured with this directory's own bench script: **4 to 8 ms a step**, plus
about 2 ms to build the graph. Median of 60 runs on SQLite in a warm process, on a 2 vCPU Intel
Xeon with Python 3.10.12. The hand-rolled version is sub-millisecond a step, so this number is
essentially LangGraph's own cost, and it moves with the machine: measure it on yours rather than
quoting mine. The line counts above do not move.

This flow makes no model calls, so the overhead above is the framework's own cost and nothing
else.

## What the framework took over, and what it did not

**Took over.** The wait itself. In the product a wait is a row and a re-read; here it is an
interrupt, and the checkpoint after every step is the resume point. The loop back after an edit
is an edge, not a call the caller has to remember to make. Three waits in one case (decision,
hand-off, report) are three lines of state rather than three screens agreeing about a status.

**Still yours.** All of it, in two places that will bite:

1. **Renaming a waiting step silently makes a pending case look finished.** The framework looks
   up the step the checkpoint says it is waiting at; if the deployed graph no longer has that
   step, it reports nothing pending, and a case that is still waiting on a person looks done.
   That is the worst kind of wrong for this product. The answer here is a row of our own saying
   which step each case waits at, checked on every resume, so a changed deploy says
   `StrandedCase` instead of lying. Tested in F5.
2. **A node that writes and then crashes is replayed.** The framework re-runs the node from the
   top on resume, so every write inside a node has to recognise its own replay. Here that means
   an identical retry is treated as the same decision, not a second one, and the hand-off and
   the report the same way. In the hand-rolled version a retry is just a refusal the caller
   handles; in the graph it is the difference between the case moving on and the case stopping.

Also still yours: concurrency. The checkpointer does not stop two workers resuming the same
thread; the database does, exactly as it does in the product, and that is what F4 leans on.

## Three sentences

I ran one real approval workflow on my own orchestrator and on LangGraph against the same
failure tests. LangGraph took over the wait and the loop and the checkpointing, and I still had
to own the database guards, the intent contract, the replay-safe writes and the record of which
step each case is waiting at. I kept the hand-rolled version for this flow because it is 114
lines shorter and needs no dependency, and I would reach for the graph when a case has several
long waits and several workers.

## Run it

```
pip install langgraph langgraph-checkpoint-sqlite pytest
python3 -m pytest tests -q          # from this directory
python3 bench/measure.py
```

Python 3.10+ and SQLite. No network, no model calls, no client data: the draft text comes from
the product's own composer on a made-up checklist.

## Limits

One workflow, one tenant, SQLite instead of Postgres, no HTTP layer, no UI. The rules are the
product's (`src/drafts/compose.py` is imported, not copied); the orchestration is what differs.
Nothing here is deployed; it is a branch, not part of the product.
