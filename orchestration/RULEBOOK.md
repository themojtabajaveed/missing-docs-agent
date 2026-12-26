# Rulebook: the approval step, ported

**Written 26 December 2026, before any LangGraph code existed in this branch.**
First commit on `langgraph-approval-proof`. If this file and the code disagree, the code is wrong.

This covers one slice of DocsDue: a chase draft exists, a person approves the exact words, the approval is
recorded, the message is handed to that person to send, and the case moves on. Nothing else is ported.

---

## 1. What the existing flow actually is

Read from `src/api/app.py` (drafts and approval), `src/drafts/compose.py` (draft text, message hash,
staleness), `src/api/queue.py` (what the queue shows a person), `db/migrations/0009_drafts.up.sql` and
`0011_handoffs.up.sql` (the database guards), and the tests named below.

**A draft** is built from one checklist snapshot and holds only the items the checklist calls missing
(`compose.compose`). No model writes it. It carries `recipient`, `subject`, `body` and the SHA-256 of exactly
what would be sent, `sha256(recipient + "\n" + subject + "\n" + body)`, computed by the database trigger, not
by the caller (`0009_drafts.up.sql`, `chase_draft_guard`).

**Where it waits.** There is no waiting process. Between "draft exists" and "message handed to a person" the
system holds a row and recomputes, on every read, whether the approval still means anything (`draft_state` in
`src/api/app.py` calls `compose.staleness`). The wait is durable because it is a row, not because anything is
suspended.

**The states** a draft version is in, as `draft_state` derives them:
`awaiting_approval`, `approved`, `rejected`, `superseded` (a newer version exists and this one was never
decided), `approval_stale` (a decision exists but is no longer usable). `approved` is only ever derived, never
stored.

**The branches.** Approve; reject (needs a reason); edit (a new version); refuse because the checklist moved
under the draft; refuse because the contact address moved; refuse because a second person must approve
(four-eyes); bounce reported, which is not retried.

**The loops.** Edit after approval makes a new version, which makes the old approval stale and puts the case
back in front of a person. A document arriving, a decision recorded, or a rule change moves the checklist
version, which makes every approval on the old version stale, so a new draft has to be made. Both loops end in
the same place: a person reading a message and saying yes.

**Several at once.** Every job carries its own drafts and its own checklist lock. The queue (`src/api/queue.py`)
sorts all jobs into lanes: `not_delivered`, `needs_decision`, `ready_to_send`, `waiting_on_client`, plus
`being_read` and `complete`.

**Two people acting at once.** `approve_draft` takes a row lock on the job's checklist (`FOR UPDATE`), then
refuses if any decision exists for that draft version. The database also enforces one decision per draft
version (`UNIQUE (tenant_id, draft_id)`) and refuses a decision whose hash, recipient or checklist version
differs from the draft's (`draft_decision_guard`). Six concurrent approvals record exactly one
(`tests/test_drafts_api.py::test_concurrent_approvals_record_exactly_one`).

**A deploy while an approval is pending** costs nothing today: the state is in Postgres and the next request
recomputes validity from it.

**What is already public.** Both GitHub repositories are public as of this writing
(`themojtabajaveed/missing-docs-agent`, 431 commits, and the clean release copy
`themojtabajaveed/docsdue-missing-docs-agent`), and both describe themselves as synthetic data only. The
repository contains no real client data: `data/synthetic_clients`, `data/eval` and the demo snapshot are
generated, client and firm names are made up, `.env.example` holds no keys, and `docs/PILOT_DISCOVERY.md`
forbids pasting real client documents or names into the repo. This port adds no client data, no keys and no
network calls.

---

## 2. Invariants both versions must obey

Each one is a rule the existing code already enforces. The right-hand column is where the existing suite
proves it today; the port must prove the same rule through the shared interface.

| # | Invariant | Existing proof |
|---|---|---|
| I1 | A draft is immutable. An edit creates a new version based on the latest one, versions move by one, and an edit cannot change the recipient. | `test_an_edit_is_a_new_version_and_makes_the_old_approval_stale`, `test_versions_move_by_one_edits_keep_the_recipient_and_nothing_is_rewritten` |
| I2 | One decision per draft version. A second decision on the same version is refused and records nothing. | `test_a_decision_binds_exactly_the_draft_and_there_is_one_per_version` |
| I3 | Only the latest version can be decided. | `test_an_older_version_cannot_be_decided` |
| I4 | A decision binds the exact message: the approver sends back the SHA-256 of what they read, and it must equal the draft's recipient, subject, body and checklist version. | `test_a_message_other_than_the_one_read_cannot_be_approved` |
| I5 | An approval is usable only while it is current. Seven reasons end it: a newer version, a changed checklist, a changed contact address, a message that differs from the approved one, an approver who is no longer a reviewer or admin, four-eyes switched on after the author approved, and no approval at all. | `compose.staleness`, `test_a_document_arriving_after_approval_makes_it_stale`, `test_a_contact_change_makes_an_approval_stale_and_blocks_approval`, `test_a_revoked_approver_makes_the_approval_stale` |
| I6 | Staleness is derived on every read from current state, never stored. | `draft_state` recomputes; `STALE_TEXT` in `compose.py` |
| I7 | Handing off requires a currently valid approval, records which decision it used, and sends nothing. The system has no send path. | `test_approve_then_export_records_what_was_approved_and_sends_nothing`, `test_there_is_no_real_send_path_at_all` |
| I8 | A send report requires an approval that was handed off. One report, one correction with a note, one not-delivered. | `send_report` in `src/api/app.py` |
| I9 | A draft cannot be made from, and an approval cannot be given on, a checklist version that is not current. | `test_approving_a_draft_made_on_an_old_checklist_is_refused` |
| I10 | Concurrent decisions: exactly one wins; every other caller is told it lost. No silent second success. | `test_concurrent_approvals_record_exactly_one` |
| I11 | Acknowledged means persisted. Anything the caller was told succeeded survives a crash of the process immediately afterwards, and nothing the caller was told succeeded can be lost or duplicated by a resume. | Not tested today; this is the point of the port |
| I12 | A refusal changes nothing. Every refusal leaves the observable state exactly as it was. | Implied by the 409 tests; the port tests it directly |

---

## 3. Failure tests both versions must pass

Pass conditions are fixed here, before either version exists. Same test code, both engines, same assertions.

**F1 Crash at every step boundary, then resume.** For every step boundary in the flow, kill the orchestrator
between the step being committed and the next step starting, rebuild a fresh instance from persisted state, and
continue. Pass when the final observable state equals the uninterrupted run's, with exactly one decision, one
handoff record and one report, and no step's effect applied twice.

**F2 Approve the same item twice.** The same version is approved twice, the second time after a restart. Pass
when exactly one decision exists, the second call is refused, and the refusal changes nothing.

**F3 Approve a draft that has been edited since it was sent for approval.** The reviewer approves the hash of
version 1 after version 2 exists. Pass when the approval is refused, version 1's approval is stale with
`a_newer_draft_version_exists`, and version 2 is still awaiting a decision.

**F4 Two workers resuming at once.** Two processes resume the same case at the same moment. Pass when exactly
one decision is recorded, the other caller is told it lost, and no interleaving produces a decision on a
version that was superseded by the other worker.

**F5 Deploy while an approval is pending.** The pending case is resumed by a newly started process built from
the same code, and separately by a process whose graph/orchestrator definition has changed (a node or step
renamed or reordered). Pass when the unchanged deploy resumes correctly, and when a changed definition that
cannot resume says so instead of silently dropping the pending approval.

**F6 A caller who says yes to something that was never read back.** Approval arrives without the read-back
hash, with a hash of different text, or with a hash the caller could not have seen (a stale version's). Pass
when all three are refused and nothing is recorded.

**D1 Differential equality (added because it is the only real proof of a faithful port).** The same scenario
script, run through both engines, produces the same observable state after every step: status, stale reasons,
decision count, handoff records, reports.

---

## 4. Rules about the tests themselves

1. These six failure tests and D1 are frozen once they first run. A change to an assertion after the first run
   is recorded in `RUNLOG.md` with the reason and the run it changes.
2. A test may be added later. A test may not be deleted or weakened to make a version pass.
3. Both versions run the same test functions. A test that only one engine can express is not a shared test.
4. If a version fails, the failure is reported in `README.md`. It is not moved into a footnote.

---

## 5. How the numbers are counted

**Orchestration lines.** Non-blank, non-comment lines in the file that decides what happens next and in what
order: `handrolled.py` for the old way, `graph.py` for LangGraph. Domain rules (`domain.py`: message hash,
versions, staleness reasons) and persistence (`store.py`) are shared by both and counted separately, because
the existing product keeps those in Postgres and in `compose.py` too. Reported as three numbers, never one.

**Framework overhead.** Wall-clock milliseconds per step, median of 200 runs on the same machine, SQLite, warm
process, identical step bodies. Reported as a footnote. This is a footnote because the flow makes no model
calls: there are no tokens to compare, and any latency difference is the framework's bookkeeping, not its work.

**What is not measured.** Model tokens (this flow has no model in it, by design, in both the product and the
port), memory, and anything under load.

---

## 6. Out of scope

Extraction, the checklist engine, upload and intake, tenancy and row-level security, the HTTP layer, the
browser UI, the review queue's presentation, and the dispatch worker's test transport. The port touches only
the path from "draft exists" to "message handed over and reported".
