# P2.3 Phone layout (R11, W1)

Commit under test: `c79d362` on a clean checkout. Base: the undo branch at `9af8d00`.

## What a person can now do

UX_PLAN.md P2.3 says: "W1 bottom tab bar and bottom action bar". UX_10_OF_10 section 5 adds: "every target is at least 48 px tall".

- **Below 641 px the rail becomes a tab bar along the bottom**, where a thumb reaches it. It has five places: Queue, Clients, Drafts, History and Shortcuts.
  - Each is at least 48 px tall and inside the screen, at 390 and at 320 px.
  - The bar keeps clear of the iPhone home indicator (`env(safe-area-inset-bottom)`).
- **Nothing is hidden under it.**
  - The page ends above the bar.
  - Whatever Tab or Shift+Tab scrolls to stops above it (WCAG 2.2 2.4.11, `scroll-padding-bottom`).
  - The undo notice from #31 sits just over it.
- **Narrow tables no longer scroll sideways.** At 320 px, the Chase drafts table used to push the page sideways (an existing fault, WCAG 1.4.10). Its cells are now tighter at 360 px and below. It keeps its columns and its table semantics.
- **Wider screens are unchanged.** At 1280 px the rail is still the column on the left.
- **The decision bar:** this applies to the UX P1 work's `.actionbar`, which this base does not have yet.
  - On a phone, every button in it is 48 px tall. UX P1.2 sets 32 px for the quiet buttons and 44 px for the main ones; UX_PLAN section 6 asks for 48.
  - It stays in the page's flow, not sticky. The reason is under "Merging with the other open work" below.

## Proved by (`tests/test_phone_ui_browser.py`, 6 tests)

| Test | What it checks |
|---|---|
| `test_the_rail_is_a_tab_bar_along_the_bottom_on_every_screen` (390×844 and 320×640) | On all six screens (queue, clients, evidence, draft, drafts, history), the bar is along the bottom and holds the five places in order, each at least 48 px tall and inside the screen. The page ends above the bar, nothing scrolls sideways, and axe finds no serious or critical violation. |
| `test_nothing_tab_reaches_is_under_the_bar_and_the_undo_notice_sits_above_it` (390 and 320) | A full Tab and Shift+Tab walk on the queue, clients, evidence and draft screens. At every stop, five sample points are checked and at least one reaches the focused element. The undo notice sits above the bar. |
| `test_wider_screens_keep_the_rail_on_the_left` | At 1280 px the rail is the column on the left, as before. |
| `test_the_decision_bar_buttons_are_48_px_and_the_bar_stays_in_the_flow` | Static checks on `phone.css`: the 48 px rule, as specific as the UX P1 rules, and no sticky or fixed decision bar. |

## Gate results

| Check | Result |
|---|---|
| `make verify-m10` (clean checkout of `c79d362`) | **PASS** (1 min 52 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `c79d362`) | **PASS** (4 min 34 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| The nine affected suites (phone, undo, states, keyboard flow, keys, review UI, public site, public UI, static guards), one run | **110 passed** on the clean checkout of `c79d362`. |
| `scripts/ux_check.py` (run from scratch, not added here), before `a116ac2` and after `c79d362` | Both runs `{"ok": true, "states": 24, "problems": 0}`. The table is **identical**: same axe findings, same number of Tab stops, none without visible focus, none hidden when focused. Only the 390 px walks of the four demo screens differ, in where the stops sit, because the rail moved to the bottom. |
| Screenshots (`before/` and `after/`) | Queue, evidence and draft at 390 and 320 px, the queue at 1280 px, and the undo notice above the bar at 390 px. No sideways scroll on any of them. |

## Merging with the other open work (local trial merges, nothing pushed)

- **UX P1.2** (`claude/magical-curie-j3415s-ux-p1-2-chain` at `b6d7d6c`) merges with no conflict. That merge was measured on all 14 evidence pages of the demo, at 390×844, 320×640 and 320×568:
  - every decision button is 48 px tall;
  - a full Tab and Shift+Tab walk finds no stop hidden;
  - axe finds no serious or critical violation (evidence page, 390 px);
  - nothing scrolls sideways;
  - the six phone tests pass on the merge.
- **Why the decision bar is not sticky.** A first version made it sticky above the tab bar. On that merge:
  - the bar sits inside the finding card, so it could only stick while the card was on screen, and let go as soon as the document came into view;
  - on the three pages with something flagged it is a five-button stack, 236 px tall. On a 320×568 phone it then covered the finding's own words (the reason, Expected and Observed) when the page opened.
  - So the rule was taken out.
- **A bottom action bar that stays in reach** (UX_10_OF_10 section 5) needs two markup changes, which are screen code and not built here:
  - the bar moved after the document;
  - the risky actions put behind "More decisions", so that only the primary and the secondary stay in the bar.
- The UX P1.3 conflict, and its three-step resolution, are unchanged from #29.

## Not verified here

- A real phone. Chromium at phone sizes was used, and the safe-area inset is 0 there.
- Touch gestures, and a phone's on-screen keyboard covering the bar.
