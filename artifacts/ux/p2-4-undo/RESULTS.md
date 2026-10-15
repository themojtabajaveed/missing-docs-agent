# P2.4: undo for local actions only (R8, W2, C-4)

Commit under test: `8853a4e`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS**. 47/47 planted defects caught (three new: Undo puts nothing back; the toast never goes; the offer outlives its screen). |
| `make verify-m9` | **PASS**. 28/28 planted defects caught. |
| Browser test (`undo_is_offered`, at 390 and 1280 px) | **Undo works for each clear.** Esc clears the search, then Undo brings back the same text and its one matching row, with focus in the search box. "0" clears the lane. "Show every job" clears every filter, and Undo (from the toast or from the palette) puts them back. **Timing.** The toast is still there at 9 s, held while hovered, and gone 10 s after the pointer leaves; an expired offer changes nothing. **Placement.** Bottom centre, and above the tab bar on a phone. **Scope.** Opening a job drops the offer. axe region, contrast and target-size are clean with the toast showing. **No decisions.** A source check confirms exactly three undoable actions, none of which calls the API. |
| axe with the toast showing (`after/toast.json`) | WCAG 2.2 AA plus best practice at 1440, 1024 and 390 px: 0 violations. The Undo button has a 2 px focus ring. |
| Pictures | `before/` and `after/`: the queue just after Esc cleared a search (before, nothing is offered) and with Undo focused, at 1440, 1024 and 390 px. |

**What is undoable, and what is not.**
- **Undoable: screen state only.** That means the search, the lane, and the view and owner filters.
- **Never undoable here: decisions.** That covers decisions on evidence, answers, corrections, approvals and hand-off reports. Each is saved with its reason, and reversing one is a new decision with its own reason (UX_10_OF_10 C-4).
- **No new keys.** Ctrl+Z stays unmapped (UX_PLAN.md section 7).

**Honest limits.**
- **Reaching Undo by keyboard.** From the search box, Tab reaches it in 49 presses, because the toast sits after the page. The quick keyboard route is the palette: Ctrl K, then "undo". The offer is a convenience, never the only way back: every cleared filter can be set again by hand.
- **Overlap.** At 1440 px the toast covers part of the bottom rows for up to 10 seconds; the toast is narrower than a row, so a focused row is never entirely hidden (2.4.11), but this was judged from the pictures, not measured by a walk with the toast up.

**Could not be verified here:**
- real screen readers announcing the toast;
- iOS VoiceOver focus behaviour on Undo;
- real phones.
