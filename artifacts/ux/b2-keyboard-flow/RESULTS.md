# P1.4 keys (2/2): the keyboard flow

Commit under test: `191fe12`, on a clean checkout. Base: the keys branch (#26) at `9240cad`. This covers UX_PLAN.md P1.4's remaining items (Q4 palette, the ? sheet's new keys, G sequences, X, A, E) and the session brief's "full keyboard flow, visible focus, no keyboard traps".

## What changed

| Item | What a person can now do | Proved by (`tests/test_keyboard_flow_ui_browser.py`) |
|---|---|---|
| **Command palette** (UX_10_OF_10 Q4; UX_PLAN.md component 17) | Ctrl K (Cmd K on a Mac) opens a modal dialog: a labelled combobox over a grouped listbox (Go to, Actions, Jobs, Clients). Each command shows its key as it is now. The arrows move and wrap, Enter opens, and Esc or Ctrl K closes. Focus goes back at once, so a command that moves focus, such as Search, keeps it. A search with no match says so. The result count is read out politely. Choosing a job opens its evidence. It works with single-key shortcuts off, and can switch them off or on itself. | `test_the_palette_finds_jobs_clients_and_commands_and_gives_focus_back` (1280 and 390 px) |
| **The job list is one Tab stop** (UX_10_OF_10 section 5: "the list (one tab stop, arrows inside)") | Only the selected row's checkbox and button are in the Tab order: 2 stops instead of 40. ↑ and ↓, Home and End move the selection, and focus follows it. Enter on a row opens it. Space on the checkbox selects the row for export. A redraw keeps focus on the selected row, which before was lost to the page. | `test_the_job_list_is_one_tab_stop_with_the_arrows_inside` (1280 and 390 px) |
| **G then Q / C / D / H, X, E, A** (UX_PLAN.md section 7) | G then a letter goes to the queue, clients, drafts or history, if the second key comes within 1.5 s. X selects the job for export, or clears it. E opens the draft editor. **A only moves focus to Approve: the Enter that follows approves** (C-6). All of these follow the WCAG 2.1.4 switch. Sequences are listed in the sheet without a Change button: they can be switched off, which is enough for 2.1.4. | `test_go_to_sequences_and_x_follow_the_switch`; `test_a_moves_focus_to_approve_and_only_the_enter_after_it_approves` (staff screen, real database: the draft stays awaiting approval after A, and is approved after Enter) |
| **No keyboard trap, focus always visible** (WCAG 2.1.2, 2.4.7, 2.4.11) | On each of the six screens, at both widths, a Tab walk and a Shift+Tab walk from the page come back round. Every stop has a 2 px focus outline or ring, and nothing covers it. The sheet and the palette keep focus inside until Esc, then hand it back. | `test_every_screen_has_a_visible_focus_at_every_stop_and_no_keyboard_trap` (1280 and 390 px) |

## Found and fixed on the way (pre-existing, from the walk and the sequences)

1. **Focus hidden under the sticky top bar on phones** (WCAG 2.2 2.4.11, Level AA; UX_10_OF_10 A4). Walking back up the Clients list with Shift+Tab at 390 px scrolled each link under the sticky rail. The fix is `scroll-padding-top` at phone width. The walk test caught it, and checks it on every screen.
2. **A slow screen could draw over the next one.** Each view loads its data and then draws, so if History's timeline answered after the person had already gone back to the queue, History replaced the queue. G-then sequences make this easy to hit, and fast clicking does too. Navigations now run one at a time, and only the latest waiting one runs (`route()` in `app.js`). The test holds the timeline request, goes to the queue, then lets the history answer, and the queue stays.
3. **The palette's focus hand-back came a moment late.** The dialog's own `close` event arrives one task after it closes. A command that moved focus, such as Search, lost it again, and a quick Ctrl K could land on the closed input. The palette now hands focus back synchronously, once.

## Gate results (UX_PLAN.md section 11)

| Check | Result |
|---|---|
| `make verify-m10` (clean checkout of `191fe12`) | **PASS** (2 min 0 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `191fe12`) | **PASS** (5 min 0 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| `tests/test_keyboard_flow_ui_browser.py`, `test_keys_ui_browser.py`, `test_review_ui_browser.py`, `test_public_site.py`, `test_public_ui_browser.py`, `test_static_guards.py` | **84 passed** in one run on the clean checkout: 9 flow, 8 keys, 15 review UI, 44 public, 8 static guards. The phase-1 test's exact inventory of character keys now includes X, E, A and the four sequences, and every one of them is shown as off and does nothing when switched off. |
| `scripts/ux_check.py` (the copy from the UX N branch, run from scratch, not added here), before `492881a` and after `191fe12` | Both runs `{"ok": true, "states": 24, "problems": 0}`: 0 serious or critical axe violations, and every Tab stop visible and never hidden, at 1440, 1024 and 390 px. axe's findings are identical before and after (the one moderate `region` on every page). **Tab stops on the demo queue: 60 before, 22 after**, at every width. Every other state is unchanged. See `before/ux_check.md` and `after/ux_check.md`. |
| Screenshots (`after/`, 1440, 1024 and 390 px) | The palette as it opens, the palette searching "fenwick", the queue with focus on a row after ↓, and the sheet with the new keys. No sideways scroll at 320, 390, 1024 or 1440 px. |

## Merging with the other open work (checked locally, nothing pushed)

- `git merge-tree` merges this branch cleanly with #17, #22, #23, #24 and #25.
- **UX P1.3 ("Instant", branch `claude/magical-curie-j3415s-ux-p1-3-instant`, no PR yet) conflicts in `app.js`, in one place.** P1.3 changed J and K in the old `onKey` to call its new two-row `select(i)`, and this stack replaced `onKey` with the command table. The tested resolution has three steps:
  1. Keep this branch's side of the conflict, the command table. P1.3's `onKey` changed nothing else.
  2. `const moveTo = (i) => select(i);`, so J, K, the arrows, Home and End move two rows, not the whole list.
  3. In P1.3's `select(i)`, add `const keepFocus = Keys ? Keys.listFocus(ol) : null;` after the clamp, and `if (keepFocus) keepFocus();` before `renderPreview(...)`. A click or a key then keeps the list one Tab stop, with focus on the selected row.

  With that, the merge of this branch with P1.3's stack (P1.3 → P1.2 → P1.1 → N → D1 → #19) passes `test_keyboard_flow_ui_browser.py`, `test_keys_ui_browser.py`, `test_review_ui_browser.py`, `test_public_ui_browser.py` and `test_public_site.py`: **85 passed**.

## What could not be verified here

- Real screen readers. The combobox and listbox follow the ARIA 1.2 pattern (`aria-activedescendant`, `aria-selected`, grouped options), but how NVDA, JAWS or VoiceOver read them is not tested.
- Safari and Firefox, where Ctrl K or Cmd K may also be claimed by the browser's own search box. The page takes it only while it has focus (UX_PLAN.md C-11).
- Speech input and switch access.

## Not done here, and why

- **The Clients list is still one Tab stop per client.** Its rows are links to each client's file, and roving them is a change to that screen's markup, which belongs to the visual work.
- **Remapping a sequence** (G then Q). Sequences can be switched off, which is what 2.1.4 asks for, and the palette reaches the same places with Ctrl K.
