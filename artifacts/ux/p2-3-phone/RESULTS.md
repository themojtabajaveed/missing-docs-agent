# P2.3: phone layout (R11, W1)

Commit under test: `6bad9d0`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS**. 44/44 planted defects caught (three new: the queue prints "null"; on a phone the sections sit at the top; the decision scrolls away). |
| `make verify-m9` | **PASS**. 28/28 planted defects caught (the M9 check follows the draft buttons' new order). |
| Browser test (`thumb_zone`, at 390 and 1280 px) | At 390 px the tab bar is fixed to the bottom of the screen, with four tabs of 58 px. The page ends above it. On a short phone (390 × 640), the evidence page holds the decision just above the tab bar while the quiet verbs are still below the screen; only the decision is held. The primary is last, full width and 48 px. A 40-stop Tab walk never leaves focus entirely behind a bar. No sideways scroll; axe is clean. At 1280 px the rail stays on the left. |
| axe and keyboard walk (`after/ux_check.md`) | Queue, clients, review and draft at 1440, 1024 and 390 px: 0 violations, 0 stops without a visible focus ring, 0 stops hidden when focused. |
| Pictures | `before/` and `after/`: full pages at 1440, 1024 and 390 px. `*/phone-viewport/`: what a 390 × 844 phone shows at the top and after a 420 px scroll, with every bar target measured (`measure.json`). |

**What changed on screen.**
- **Phone (under 640 px).** The four sections moved from a bar at the top to a tab bar at the bottom, in thumb reach. The current tab is marked by an ink edge and `aria-current`.
- **Evidence page on a phone.** The decision (secondary, then the primary) is held just above the tab bar while the finding scrolls. The rare or risky verbs ("Dispute the date…", "Waive item…", "Not applicable…") stay in the card, now 48 px tall.
- **Chase draft on a phone.** The decision and the line saying what approval does are held the same way.
- **Draft buttons, at every width.** They now read secondary first and primary last, so the primary is on the right on a wide screen and bottom-most on a phone (UX_PLAN.md section 6). The same buttons, labels and rules; nothing else moved.
- **The evidence page at 1440 and 1024 px** is pixel-identical to before.
- **Bug fixed (its own commit, `1d2d8ee`).** The queue printed the word "null" under the filters at every width while jobs still needed a person; a regression from P1.5. A browser test now fails on any "null" or "undefined" text in the page, and it fails without the fix.

**Could not be verified here.**
- Real phones (iOS Safari, Android Chrome), including the home-indicator inset (`env(safe-area-inset-bottom)` is 0 in desktop Chromium).
- Thumb reach with real hands.
- Screen readers announcing the tab bar.
- On-screen keyboards covering the held bar while typing a reason.
