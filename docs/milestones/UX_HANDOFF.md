# UX work: handoff (14–15 Oct 2026)

**Status:** Phases 1 and 2 of [UX_PLAN.md](UX_PLAN.md) are complete. Every PR is labelled, open, and stacked one on the next, so they merge in order without conflicts. **Nothing is merged or deployed. `main` is untouched.**

## The stack (merge in this order; each targets the one above it)

| PR | Branch | What |
|---|---|---|
| #19 | `claude/magical-curie-j3415s-ui-craft` | Craft pass, product screenshots, UX_10_OF_10.md and UX_PLAN.md. Targets the M10 branch (#16). |
| #20 | `…-demo-dates` | D1: realistic VAT deadlines on the dataset's own date; overdue jobs marked. |
| #21 | `…-ux-name` | The product name as one constant, `product.NAME`, with a test. |
| #22 | `…-ux-p1-1-evidence` | P1.1: evidence beside every issue. |
| #24 | `…-ux-p1-2-chain` | P1.2: the proof chain on every job; UK time. |
| #34 | `…-ux-p1-3-instant` | P1.3: instant selection (600 jobs: 62 ms → 1.3 ms per key). |
| #35 | `…-ux-p1-4-keys` | P1.4: Ctrl/⌘ K palette, ? sheet, single-key off switch (WCAG 2.1.4). |
| #36 | `…-ux-p1-5-triage` | P1.5: a queue that can end, and deadlines in every row. |
| #37 | `…-ux-p1-6-states` | P1.6: honest error, not-in-demo and offline states. |
| #38 | `…-ux-p1-7-a11y` | P1.7: WCAG 2.2 AA. |
| #39 | `…-ux-p2-1-trust` | P2.1: the trust page, "What DocsDue does and does not do". |
| #40 | `…-ux-p2-2-identity` | P2.2: a favicon from `product.NAME`, page titles for shared links, print styles. |
| #41 | `…-ux-p2-3-phone` | P2.3: the phone layout, with a bottom tab bar and the decision held in thumb reach. It also fixes a stray "null" in the queue (a P1.5 regression). |
| #42 | `…-ux-p2-4-undo` | P2.4: undo for local actions only (a cleared search, lane or filter set); decisions are never undone. |
| (this) | `…-ux-p2-5-sourced` | P2.5: each line of a chase draft names the checklist item it came from. |

Each PR has `artifacts/ux/<pr>/RESULTS.md` with:
- verify-m10 and verify-m9 on a clean checkout;
- the axe and keyboard walk (`scripts/ux_check.py`);
- before/after screenshots at 1440, 1024 and 390 px;
- what could not be verified.

## How to resume
1. `git fetch`, then check out the top branch: `claude/magical-curie-j3415s-ux-p2-5-sourced`.
2. Run `make VENV=.venv verify-m10` and `make VENV=.venv verify-m9`. Each needs PostgreSQL 16 running (`service postgresql start`).
3. **After any change to `src/api/static/review/app.js` or `app.css`,** check that every planted-defect pattern in `scripts/m9_audit.py` and `scripts/m10_audit.py` still matches exactly once. Patterns went stale three times (P1.2, P1.5 and P2.3), and verify-m9 caught each one. The M10 check now also plants defects in `app.css` (the `CS` target).
4. Evidence for a new PR:
   - `python scripts/capture_site_shots.py OUT --src <before-checkout>/src --widths 1440,1024,390 --only <states>`;
   - `python scripts/ux_check.py OUT`.

## Next (after UX_PLAN.md; not started)
1. **Landing hero L1–L3:** one legible, real finding.
2. **Staff screens:** move them to `product.NAME`.
3. **Page viewer:** zoom.
4. **Pilot form:** the planned tweaks.
5. **W3, two people on one job:** explain the server's refusal of a stale decision and offer "Reload".
6. **Known limits carried forward:**
   - **Undo by keyboard.** Undo is 49 Tab stops away; the palette is the quick route. A focus-return design is worth considering.
   - **P2.5 labels.** Only "- " request lines get one; a sentence-by-sentence map needs composer spans.
   - **Not yet checked on hardware.** Real phones and screen readers have not been tried.
