# Run log

Every change to a frozen test or to the contract, with the reason, as RULEBOOK.md section 4
requires.

## 26 December 2026 — first run

29 tests written, 28 run on both engines, 26 passed. Two failed, both LangGraph:

1. **F2, a second person approving the same version**, after the first approval had landed but
   before the graph had checkpointed it. The graph resumed its pending decision step with the
   second person's answer; the answer was refused, but the refusal routed the case back to the
   decision step instead of leaving it where it actually was.
2. **F3, handing off a draft an edit had invalidated**, when the case had already moved on to
   the newer version. The intent meant for the hand-off step arrived at the decision step and
   was read as the answer to it.

Both are one defect: the graph accepted an answer it was not waiting for. The tests were right.

## The fix: the intent contract

A case waits at exactly one step: `decision`, `handoff`, `report`, or nothing. An intent is
accepted only if it is legal at that step, or if it is the replay of an effect already recorded
(a caller that never saw the first answer must be able to ask again). Anything else is refused
with `not_the_pending_step` and a message naming the step the case is actually waiting at, and
an intent aimed at a version the case has moved past is refused with `not_the_latest_draft`.

Implemented once, in `approval/domain.py` (`check_intent`), and called by both engines before
either does anything. The graph now refuses before it resumes, so an answer can never land on
the wrong step.

## Test changes made after the first run

Three assertions changed, none weakened in substance, all because the refusal now happens
earlier and says more:

1. `test_f2_a_second_person_approving_the_same_version_is_refused`: asserted the code
   `already_decided`; now asserts that the approval is refused, that the refusal message names
   the step the case is waiting at, that exactly one decision exists, and that it is still the
   reviewer's. Stronger than before.
2. `test_f3_approving_a_draft_edited_since_it_was_sent`: asserted one of two codes; now asserts
   the approval is refused, no decision is recorded, the edited version is superseded and the
   newer one is still awaiting a decision.
3. `test_f3_an_approval_that_an_edit_invalidated_cannot_be_handed_off`: asserted the code
   `not_handoffable`; now asserts the hand-off is refused, nothing is recorded, and the approval
   is still visibly stale. The `not_handoffable` rule itself is now proven directly by
   `test_a_stale_approval_cannot_be_handed_off_even_when_it_is_the_latest_draft`, which calls the
   rule function with no orchestrator in the way.

No test was deleted. One test was added (the rule-level stale hand-off test above).
