# P1.4 keys (1/2): single-key shortcuts can be switched off or remapped (WCAG 2.1.4)

Commits under test: `980ee54` (the layer) and `492881a` (the demo stores nothing; see below), each on a clean checkout (a separate git worktree). Base: the M10 branch at `9d3ccac`.

## The criterion

WCAG 2.2 success criterion 2.1.4 Character Key Shortcuts (Level A). The normative text was read from the W3C's own source repository, because w3.org is blocked from this environment (`github.com/w3c/wcag`, `guidelines/sc/21/character-key-shortcuts.html`, main branch, fetched 14 Oct 2026):

> If a keyboard shortcut is implemented in content using only letter (including upper- and lower-case letters), punctuation, number, or symbol characters, then at least one of the following is true:
> **Turn off:** A mechanism is available to turn the shortcut off;
> **Remap:** A mechanism is available to remap the shortcut to include one or more non-printable keyboard keys (e.g., Ctrl, Alt);
> **Active only on focus:** The keyboard shortcut for a user interface component is only active when that component has focus.

It matches the wording quoted in UX_PLAN.md section 7. The W3C's Understanding page (same repository, `understanding/21/character-key-shortcuts.html`) adds four points used here:

- `?` counts, even though it needs Shift.
- Sequences such as G then A count.
- A two-step shortcut that starts with a non-printable key is not affected.
- In its example, the character key shortcuts "are not the only way to carry out these commands".

## Before (`9d3ccac`): fails

The review screen (`/review`, and the public demo, which serves the same script) bound J, K, R, D, /, 1–4, 0 and ? in one document-wide `keydown` handler. Nothing could turn them off or remap them, and none of them was limited to a focused component. That is a Level A failure, as UX_10_OF_10 Q4 and A1 said.

## After (`980ee54`, `492881a`): passes, by Turn off and by Remap

| What 2.1.4 needs | What the screen does | Proved by (`tests/test_keys_ui_browser.py`) |
|---|---|---|
| Find every character shortcut | The screen's character shortcuts are exactly J, K, R, D, /, 1–4, 0 and ?. Every key now goes through `keys.js`, and `app.js` has no key handler of its own. | `test_the_standard_keys_are_on_and_the_switch_is_on_every_screen`, `test_the_shortcut_layer_inserts_text_only_makes_no_request_and_is_the_only_key_handler` |
| A mechanism to turn them off, available on every screen | A "Shortcuts" button in every screen's rail (queue, clients, evidence, draft, drafts, history) opens a modal dialog that holds the switch. The `?` key opens it too. It works by Tab, and focus goes back to the button. Tested at 390 and 1280 px. | `test_the_standard_keys_are_on_and_the_switch_is_on_every_screen` |
| Off means off | With the switch off, none of the 11 keys does anything, with or without Shift. Enter, Esc and Tab keep working. The choice holds while moving between screens. | `test_switched_off_no_character_key_does_anything_and_the_demo_stores_nothing`; on the staff screen it also survives a reload: `test_the_staff_screen_remembers_the_choice_in_this_browser_and_copes_with_blocked_storage` |
| A mechanism to remap to a non-printable key | Each key has a Change button. Alt (Option on a Mac) plus a key is accepted, and keeps working with single keys off. Clashes, Ctrl or Cmd combinations, and keys that have their own job are refused, and the reason is read out. | `test_a_shortcut_remapped_to_alt_keeps_working_with_single_keys_off` |
| The shortcuts are not the only way | Every action still has a button or link on screen: the rows, Review evidence, Chase draft, the search box, the lanes, the crumb and the rail. | (unchanged screens) |
| The default conforms | Shortcuts start on, which is the M9 behaviour the founder uses. That conforms, because the mechanism is present and can be reached on every screen from the first load. | as above |

Behaviour that is new or tightened:

- Nothing fires while typing in a text field, during IME composition, with a dialog open, or with Ctrl or Cmd held.
- A held key repeats only J and K.
- R now works when focus is on a row. Enter on a button stays that button's own.
- Each lane button and the search box carry `aria-keyshortcuts`, which is removed when the key is off.

## Where the setting is kept

The setting is never sent: `keys.js` makes no request of any kind, which a static test checks.

- **The public demo stores nothing on the visitor's device** (`492881a`). The compliance PR (#23) promises on `/cookies` that no page, the demo included, uses local storage, session storage or anything like them. So on the demo the choice lives in memory: it holds while the visitor moves between screens, and a reload brings back the standard keys. The sheet says so ("In this demo your choices last until you reload the page. Nothing is stored on your device."). Tested: local and session storage and cookies stay empty after the setting changes, and a reload starts with the standard keys. Merged locally with #23, its own storage test (`tests/test_public_legal_browser.py`) and legal tests pass with this branch: 30 passed together with this branch's tests.
- **The staff screen (`/review`) remembers the choice in this browser**, under one `localStorage` key, `docsdue.keys`. The key is written only while the setting differs from the standard keys, and removed when the person goes back to them. If storage is blocked, the switch still works until the page is closed. All three are tested on the staff screen against a real database. This is a preference the staff member sets themselves, on the practice's own screen, and nothing is shown to the public.

UX_PLAN.md section 7 said `localStorage` for both screens. The demo departs from that only because of the public cookies promise.

## Gate results (UX_PLAN.md section 11)

| Check | Result |
|---|---|
| `make verify-m10` (clean checkout of `980ee54`) | **PASS** (2 min 6 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m10` (clean checkout of `492881a`) | **PASS** (1 min 58 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `980ee54`; this change touches the M9 screen) | **PASS** (5 min 10 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `492881a`) | **PASS** (5 min 3 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| `tests/test_keys_ui_browser.py` (`492881a`) | **8 passed**: 2 widths of the every-screen test and of the off test (the demo stores nothing), remap, typing/IME/dialog/repeat, the staff `/review` screen on a real database (remembered across a reload, the exact stored value and its removal, blocked storage), and the static checks. |
| `tests/test_review_ui_browser.py`, `test_public_site.py`, `test_public_ui_browser.py`, `test_static_guards.py` | **67 passed**. The M9 keyboard test (J/K, `/`, Esc, lanes, Enter, D) passes unchanged on the standard keys. |
| `scripts/ux_check.py` (the copy from the UX-N branch, `864b52b`, run from scratch, not added here) | before and after: **0 serious or critical** axe violations, every Tab stop has a visible focus, and none is hidden, across 8 states at 1440, 1024 and 390 px (24 runs each). The one moderate `region` finding is the same on every page before and after, so it is not from this change. Tab stops: +1 on every demo screen (the Shortcuts button) and +1 on the queue (the hint's "All shortcuts"). `before/ux_check.md`, `after/ux_check.md`. |
| Trial merges with the other open PRs (`git merge-tree`, local only, nothing pushed) | Merges cleanly with #17, #22, #23, #24 and #25. Merged with #24's stack (P1.2 → P1.1 → N → D1 → #19): `36 passed` (this branch's tests, `test_public_ui_browser.py`, `test_review_ui_browser.py`). Merged with #23: `30 passed` (`test_public_legal_browser.py`, `test_public_legal.py`, this branch's tests). |
| Screenshots | `before/` and `after/` at 1440, 1024 and 390 px: the queue and its key hint. `after/` also has the hint with single keys off, the sheet, a key being chosen (390 px), and a key remapped to Alt with single keys off. No sideways scroll at 320, 390, 1024 or 1440 px. |

## What could not be verified here

- Real screen readers (NVDA, JAWS, VoiceOver). The dialog, the `role="switch"` checkbox and the polite live region follow the standard patterns, but no assistive technology was run.
- Speech input (Dragon, Voice Control, Talon), which is the case 2.1.4 exists for.
- Safari and Firefox, a real Mac, and non-US keyboard layouts. Only Chromium on Linux is installed.
  - Remapped keys match the physical key, so the characters Option types on a Mac should not matter. Only the label shown could differ.
  - The standard keys match the character typed, as M9 did.
- Alt combinations that a browser keeps for itself on Windows (Alt+D, Alt+F and others). The page cannot refuse those in advance. If one does not work, the person can choose another key.
- w3.org directly. The text came from the W3C's source repository instead.

## Outside this branch's files, for their owners

- **Compliance (#23).** No change is needed on `/cookies` or the privacy notice: the public demo stores nothing. `docs/compliance/COOKIES_AND_TRACKING.md` lists "a stored keyboard-shortcut switch" as a future risk, with its owner as whoever builds P1.4. That risk does not arise for the public site. The staff screen's `localStorage` key is not part of the public site.
- **The UX P1 visual PRs.** This branch changes only the keyboard section of `app.js`, the queue's hint line, two `aria-keyshortcuts` attributes, two lines in `index.html`'s `<head>` and the asset list in `review_pages.py`. It should merge cleanly with changes to the screens.
