# P1.4: keyboard-first, with a command palette, a shortcut sheet and an off switch (R4; WCAG 2.1.4)

Commit under test: `49cfd9a`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (212 s). 37/37 planted defects caught, including the new "single-key shortcuts cannot be turned off" and "Ctrl K opens no palette". |
| `make verify-m9` | **PASS** (313 s). 28/28 planted defects caught. The M9 keyboard tests (J, K, /, Esc, lanes, Enter, D) pass unchanged. |
| `make test-handoff-ui` | 8 passed. |
| `scripts/ux_check.py` (after) | Queue and draft at 1440, 1024 and 390 px: 0 serious or critical axe violations; every Tab stop has a visible focus and is never hidden. axe also runs on the open palette and sheet in the new browser test. |
| Screenshots | `before/` and `after/` demo-queue at three widths, plus `after/palette-*.png` and `after/shortcut-sheet-*.png`. |

**WCAG 2.1.4 (Character Key Shortcuts, Level A).** The wording was checked from the W3C's machine-readable WCAG data (see UX_PLAN.md section 7).
- Before this PR, J, K, R, D, /, 0–4 and ? were live with no off switch: a failure.
- Now every character-key shortcut can be turned off, from the sheet or the palette, and the choice is remembered in this browser.
- Ctrl/⌘ K, Esc, Enter and the arrow keys stay on, because they are not character keys.

**Safety.** A on a draft only moves focus to Approve. It never approves; Enter on that button does, through the existing approval with its fingerprint. In the demo, A and E say "Demo only".

**Could not be verified here:**
- real screen readers with the palette (axe and the role and ARIA checks only);
- Safari's handling of ⌘ K.
