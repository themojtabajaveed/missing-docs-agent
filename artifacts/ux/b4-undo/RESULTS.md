# P2.4 Undo, local only (R8, W2)

Commits under test: `a116ac2` on a clean checkout, and `e88e627`, which changes only the notice's CSS (it wrapped on a phone). Base: the states branch at `66405d0`.

## What a person can now do

UX_PLAN.md P2.4 says: "W2 toast". UX_10_OF_10 W2 says: "Undo for local actions (a cleared filter, a dismissed notice) as a 10-second toast. Decisions keep their reason step (C-4)."

- Clearing a filter shows a notice at the bottom centre: "Search cleared." or "Showing all lanes.", with **Undo**. It is announced politely (`role="status"`). The filters it covers:
  - Esc in the search box;
  - the empty list's buttons (Clear the search, Show all lanes, Show everyone's jobs, Show all jobs);
  - leaving a lane by its key, 0 or the lane's number again.
- **Undo puts back exactly what was cleared**: the search, lane, owner and view. Z does the same, and so does the command palette while the notice shows.
- The notice lasts **10 seconds**. It waits while the pointer or focus is on it, and goes when the screen changes.
- **Z is a character key.** It follows the WCAG 2.1.4 switch from #26 and can be remapped. When it is off, the notice does not show it, and the button always works.
- **Never a decision.** Decisions are audited with their reasons, so a decision is reversed by a new decision with its own reason, never by an undo (C-4). A static test checks that the decision paths (`act`, the reason, draft-edit, answer and correction forms) offer no undo, and that only these four filter changes call it.

A dismissed notice is not covered: the screen has no dismissable notices. The status and state lines are not dismissable.

## Proved by (`tests/test_undo_ui_browser.py`, 6 tests)

| Test | What it checks |
|---|---|
| `test_a_cleared_search_comes_back_with_undo` (390 and 1280 px) | Esc clears, the notice and its role, axe with no serious or critical violation, no sideways scroll, and Undo bringing back the exact search and rows |
| `test_leaving_a_lane_comes_back_with_z_and_the_palette_offers_it` | The empty list's "Show all lanes", the palette entry, Z putting the lane back with the search as it was, and the lane key leaving its lane |
| `test_the_notice_lasts_ten_seconds_and_waits_while_it_has_focus` | Playwright's fake clock: still there at 9 s and gone at 10.5 s; held for 30 s while focused, then gone 10 s after focus leaves; gone on a screen change |
| `test_z_follows_the_switch_and_the_button_always_works` | With single keys off, Z does nothing, no key is shown on the button, and the button still works |
| `test_only_filters_can_be_undone_never_a_decision` | Static checks on `app.js` |

## Gate results

| Check | Result |
|---|---|
| `make verify-m10` (clean checkout of `a116ac2`) | **PASS** (1 min 59 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `a116ac2`) | **PASS** (4 min 57 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| The eight affected suites (undo, states, keyboard flow, keys, review UI, public site, public UI, static guards), one run | **104 passed** on the clean checkout of `a116ac2`, and **104 passed** again on `e88e627`. |
| `scripts/ux_check.py`, before `bfee6d7` and after `a116ac2` | Both runs `{"ok": true, "states": 24, "problems": 0}`. The table and axe findings are **identical**, because the notice appears only after a filter is cleared. The notice itself passes axe at 390 and 1280 px in the test above. |
| Screenshots (`after/undo-notice-*.png`, 1440, 1024 and 390 px, taken on `e88e627`) | The notice after Esc cleared a search. No sideways scroll. |

## Not verified here

- Screen readers announcing the notice. It uses the polite status pattern.
- Touch: holding a finger on the notice does not pause it. Pausing is on hover and focus only.
