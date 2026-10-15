# Edge-case states: offline, did not load, not there, sign-in ended, empty, long and right-to-left names, reduced motion, forced colours

Commits under test: `bfee6d7` on a clean checkout, and `1ad8fc5`, which changes only one test (it raced on a slower screen). Base: the keyboard-flow branch (#29) at `d424b6c`.

This covers the session brief's edge-case states and UX_10_OF_10 section 4 and S1, S3, S4, S5 and S6, through the interaction layer. One new module, `states.js` with `states.css`, holds them. `app.js` changes only in its data function `api()`, the router, the empty list's way out, and History's missing error handling.

## Each state, and how it is proved (`tests/test_states_ui_browser.py`, 14 tests, route interception and emulation only)

| State | What a person sees | Test |
|---|---|---|
| **Offline** (S3) | A line at the top: "You're offline." On the staff screen it adds: "Nothing you decided is lost: decisions are saved when you make them." On both: "Anything that did not load will load again when you're back." A screen that did load is left alone, so text typed into it is not lost. A screen that did not load loads by itself once the browser is back online. | `test_offline_says_so_keeps_what_loaded_and_loads_the_rest_when_back` |
| **A screen that did not load** (S1) | The screen's own error now says what happened, whether anything was lost, and what to do. For example: "The server had a problem (HTTP 500). Nothing was changed. Try again in a moment." The line at the top adds **Try again**, which works. The line does not repeat a sentence the screen already shows. It names a failure the screen does not mention, such as the evidence page's extracted values failing to load. | `test_a_screen_that_did_not_load_says_what_happened_and_try_again_works` (390 and 1280 px, axe), `test_a_screen_whose_request_got_no_answer_says_so`, `test_a_part_the_screen_does_not_mention_is_named_in_the_line` |
| **A write without a clear answer** | "The server did not answer. It may not have been saved: reload this screen to check before you try again." A read can say "Nothing was changed". A write that got no answer cannot, so it says to check first. The message stays where the decision was made, not in the screen line. | `test_a_write_without_a_clear_answer_says_it_may_not_have_been_saved` (staff screen, real database) |
| **Not in the demo** (S5) | "This is not in the demo dataset." The line adds **Back to the queue**. This applies only when the job itself is missing: an optional lookup that is not found inside a page that did load never offers the way back. | `test_a_job_that_is_not_in_the_demo_says_so_with_the_way_back` |
| **Sign-in ended** (S4, staff only) | "Your sign-in has ended. Nothing you decided is lost. Open a new sign-in link to carry on." One line is shown, not a second failure on top. | `test_a_sign_in_that_ended_says_nothing_is_lost_and_what_to_do` (staff screen, real database) |
| **Empty list** (S6) | "No job matches these filters.", then a button for each filter that is hiding everything: "Clear the search", "Show all lanes", "Show everyone's jobs", "Show all jobs". Focus lands in the list it brings back. | `test_an_empty_list_offers_a_button_for_each_filter_hiding_everything` |
| **Long, right-to-left and overriding names** (section 4) | Tested with a 120-character name, an Arabic business name, and a name carrying U+202E (RIGHT-TO-LEFT OVERRIDE). None pushes the page sideways at 320, 390 or 1280 px. Each is cut with an ellipsis in rows and wraps in the detail heading. Each is isolated (`unicode-bidi: plaintext`), so the row's status stays after the name with its words intact. The server already strips bidi controls from file names and refuses them in names. This is defence in depth. | `test_long_and_right_to_left_names_never_push_the_page_sideways` |
| **Reduced motion** | Nothing animates: the dialogs' fade is dropped, as is any other animation or transition. | `test_reduced_motion_stops_the_fade_and_forced_colours_keep_the_selection_visible` |
| **Forced colours** (Windows contrast themes; UX_10_OF_10 A5) | The selected row, the pressed lane and the current page get a `Highlight` outline. Box-shadows vanish in that mode, which is why the selection used to disappear. Chips, step numbers and the lane dots get a border. | same test, and `after/forced-colours-1440.png` |
| **A right-to-left page** | The layout mirrors, the selection bars sit on the reading side, and the page no longer scrolls sideways. Before, the skip link was parked off the end side and made the page 1,389 px wide at 390 px. Keys, the palette and the sheet still work. | `test_a_right_to_left_page_still_works` (390 and 1280 px) |

Loading is not repeated here. UX P1.3 ("Instant") shows nothing for a wait under a second, then a loading line. The demo's own "waking up" notice at 3 s is unchanged (C-10).

## Gate results

| Check | Result |
|---|---|
| `make verify-m10` (clean checkout of `bfee6d7`) | **PASS** (2 min 0 s). test-public 38, test-public-db 6, test-public-ui 6; lifecycle 29 steps; 30/30 planted defects caught; verify PASS. |
| `make verify-m9` (clean checkout of `bfee6d7`) | **PASS** (5 min 4 s). test-review 40, test-review-ui 15; lifecycle 40 steps; dense demo checked twice, identical (20 jobs); 28/28 planted defects caught; verify PASS. |
| The seven affected suites (states, keyboard flow, keys, review UI, public site, public UI, static guards), one run | **98 passed** on the clean checkout of `bfee6d7`, and **98 passed** again on `1ad8fc5`. |
| `scripts/ux_check.py` (run from scratch, not added here), before `191fe12` and after `bfee6d7` | Both runs `{"ok": true, "states": 24, "problems": 0}`. The table and axe findings are **identical** before and after: the states appear only when something is wrong, so every normal screen is unchanged. |
| Screenshots (`after/`) | Offline, did not load and not in the demo, at 1440 and 390 px. The empty list with its two buttons, at 1440 and 390 px. Long, right-to-left and overriding names at 320 and 390 px. Forced colours at 1440 px. A right-to-left page at 1440 and 390 px. |

## Merging with the other open work (local trial merges, nothing pushed)

- Clean with #17, #22, #23, #24 and #25, and with session C's `staff-hardening` and `merge-readiness` branches.
- **UX P1.3 conflicts in the same single place as #29**: the old `onKey`. #29's three-step resolution applies unchanged. On that merge (P1.3's whole stack plus this branch), the states, keyboard-flow, keys, review UI, public UI and public site suites give **99 passed**.

## What could not be verified here

- Real screen readers announcing the polite state line.
- A real Windows contrast theme. Chromium's forced-colours emulation was used.
- Real network loss on a laptop. Playwright's `set_offline` fires the same `offline` and `online` events.
- A right-to-left translation of the screen's own words. Only the layout was checked.

## Not done, and why

- **The first load of the page while offline.** It still shows the start-up error from `start()`, which does not go through `api()`. It does not yet reload by itself when the browser is back online. That needs a change to `start()`, which is screen code.
- **The skeleton loading shapes** (UX_10_OF_10 S2) belong with UX P1.3.
