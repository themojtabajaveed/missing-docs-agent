# P1.7: WCAG 2.2 AA (R9)

Commit under test: `b80699b`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (266 s). 40/40 planted defects caught, including the new "the row checkbox is a 15 px target". |
| `make verify-m9` | **PASS** (302 s). 28/28 planted defects caught. |
| `make test-handoff-ui` | 8 passed. |
| M9 and M10 browser tests and site tests | 78 passed. |
| `scripts/ux_check.py`, every state at 1440, 1024 and 390 px (24 states) | 0 serious or critical axe violations, before and after. The moderate `region` landmark finding appeared on **24/24 states before and 0/24 after**. |
| New browser test | Reflow at 320 px on three screens, a target of at least 24 px, axe `region` and `target-size`, forced colours, and a relative root size. |
| Screenshots | `before/` (#37) and `after/`: landing, queue and draft at three widths, plus `forced-colours-queue-1440.png` before and after. |

**What changed:**
1. **Row checkbox target:** the first column is now its label, 28 × 40 px (WCAG 2.5.8 asks for 24 × 24).
2. **Root text size:** 87.5% instead of a fixed 14 px, so the reader's own text-size setting applies.
3. **Focus clear of the sticky bar:** at 390 px, `scroll-padding` keeps the focused element out from under it (2.4.11).
4. **Forced colours:** the selected row, pressed lanes and palette choice use outlines, because box-shadows vanish in Windows contrast themes.
5. **Landmarks:** the demo banner is a labelled region, so every part of the page sits in a landmark.
6. **Status shapes:** each chip carries a CSS shape beside its word (square, diamond, ring, tick), so colour is never the only cue.
7. **Form errors:** reason forms show the error beside the field (`aria-invalid`, `aria-describedby`).
8. **Draft layout:** the chase draft sits beside its proof chain from 1024 px.

**Could not be verified here:** real screen readers; Windows High Contrast itself (Chromium's forced-colours emulation was used); browser zoom on real devices.
