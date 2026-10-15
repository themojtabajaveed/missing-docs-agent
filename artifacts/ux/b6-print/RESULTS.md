# P2.2 Print styles (R12, M6)

Commits under test: `16bb004` on a clean checkout, and `dd50736`, which changes only one test check (found on a local merge with UX P1.2). Base: the phone branch (#32) at `a37f4cd`.

## What a person can now do

UX_10_OF_10 M6 asks for a "Print stylesheet for the proof chain and the message, with the demo label kept", because practices keep paper or PDF on file. Its Print / PDF row lists:

- no rail or filters;
- black on white;
- the full fingerprint;
- the demo label kept;
- no page break inside a step.

It is verified with `page.pdf()` on the draft page.

Printing any screen, or saving it as a PDF, now gives:

- **The words only.** The rail, filters, lanes, buttons, forms, key hints, the state line, the undo notice and the "back to the queue" link are gone. A button's own hint goes with it ("Opens a pre-filled draft…"), and so does a line made only of buttons ("Or: Open in mail app · Copy text"). The draft's "Did you send it?" block goes too: its answers are buttons, and the proof chain already records them.
- **Black on white, with lines where colour used to mark things:** chips, step numbers, pinned evidence and cards get a border.
- **One column as wide as the paper.** Before, the draft printed with the screen's rail, buttons and coloured chips (`before/print-draft-p1.png`).
- **The whole queue,** not the first rows of a scrolling box. Names wrap instead of being cut with an ellipsis.
- **The fingerprint in full,** wrapping rather than cut.
- **The demo label kept,** in a ruled box at the top. The demo notes stay too.
- **No proof-chain step split across two pages.** Headings stay with what follows them.
- **A document page small enough to sit beside its finding.** The evidence page prints on 2 pages instead of 3.
- **The UX P1.2 one-line chain** (#24, not on this base) marks a done step with a filled dot and says "(done)" only to screen readers. On paper the dot prints black and "(done)" prints in words.

On a screen, nothing changes: every rule is inside `@media print`.

## Proved by (`tests/test_print_ui_browser.py`, 9 tests)

| Test | What it checks |
|---|---|
| `test_the_draft_prints_its_message_and_proof_chain_with_the_full_fingerprint` | The draft with all four steps done, printed with `page.pdf()` (A4), its text read back with pypdf. The PDF holds the demo label, the subject, "Proof chain", the four steps "(done)", the full 64-character fingerprint and "Opening Gmail is not proof of sending." It does not hold Shortcuts, Edit, Copy text, Open in mail app, Did you send it?, the back link, the button hint or the "Or:" line. It is at most 3 pages (it prints on 2). Every step has `break-inside: avoid`. |
| `test_every_screen_prints_black_on_white_without_what_only_works_on_a_screen` (queue, clients, evidence, draft, drafts, history) | Under print media: nothing that only works on a screen is shown, every text is black, every background is white (or black), the demo label is shown, and the page is one column as wide as the paper. The screen itself is unchanged. |
| `test_the_queue_prints_every_job_not_a_scrolling_box` | All 20 rows printed, the list not cut, no name cut short |
| `test_print_css_applies_only_to_print_and_is_linked_from_the_shell` | Every rule inside the one `@media print` block, no `url()` or `@import`, linked last in the shell, served by `review_pages` |

With `print.css` emptied, all 9 tests fail. With it, all 9 pass.

## Gate results

| Check | Result |
|---|---|
| `make verify-m10` (clean checkout of `16bb004`) | **PASS** (1 min 56 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `16bb004`) | **PASS** (4 min 56 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| The ten affected suites (print, phone, undo, states, keyboard flow, keys, review UI, public site, public UI, static guards), one run | **119 passed** on the clean checkout of `16bb004`. On a clean checkout of `dd50736`, the print, phone and static-guard suites give **23 passed**. |
| `scripts/ux_check.py` (run from scratch, not added here), before `c79d362` and after `dd50736` | Both runs `{"ok": true, "states": 24, "problems": 0}`. At every state and width, the axe findings and **every keyboard-walk stop are identical**: on a screen, nothing changed. |
| Printouts (`before/` and `after/`, A4 PDFs from Chromium and each page as PNG) | The draft (2 pages), the evidence page (3 pages before, 2 after) and the queue (2 pages). |

## Merging with the other open work (local trial merges, nothing pushed)

- **Clean** with #17, #18, #19, #20, #21, #22, #23, #24, #25, #27 and #28 (`git merge-tree`).
- **UX P1.3** conflicts only in the one known place from #29 (the old `onKey`), and #29's three-step resolution applies.
- **On a local merge with #24 (UX P1.2)**, these all pass, 16 in total:
  - the 9 print tests;
  - the 6 phone tests;
  - a check of #24's one-line chain on paper: done dots black, and "(done)" 35 px wide on paper against 1 px (screen-reader only) on screen.

## Not verified here

- Firefox and Safari print engines. Only Chromium's PDF output was checked. Hiding a line of buttons uses `:has()`, which current Firefox and Safari support.
- Real paper. The browser's own header and footer (title, address, page numbers) are left to the browser.
