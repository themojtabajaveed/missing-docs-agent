# UX work: handoff (14–15 Oct 2026)

**Status:** Phase 1 of [UX_PLAN.md](UX_PLAN.md) is complete. Every PR is labelled, open, and stacked one on the next, so they merge in order without conflicts. **Nothing is merged or deployed. `main` is untouched.**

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
| (this) | `…-ux-p1-7-a11y` | P1.7: WCAG 2.2 AA. |

Each PR has `artifacts/ux/<pr>/RESULTS.md` with:
- verify-m10 and verify-m9 on a clean checkout;
- the axe and keyboard walk (`scripts/ux_check.py`);
- before/after screenshots at 1440, 1024 and 390 px;
- what could not be verified.

## How to resume
1. `git fetch`, then check out the top branch: `claude/magical-curie-j3415s-ux-p1-7-a11y`.
2. Run `make VENV=.venv verify-m10` and `make VENV=.venv verify-m9`. Each needs PostgreSQL 16 running (`service postgresql start`).
3. **After any change to `src/api/static/review/app.js`,** check that every planted-defect pattern in `scripts/m9_audit.py` and `scripts/m10_audit.py` still matches exactly once. Twice a pattern went stale (P1.2 and P1.5), and verify-m9 caught both.
4. Evidence for a new PR:
   - `python scripts/capture_site_shots.py OUT --src <before-checkout>/src --widths 1440,1024,390 --only <states>`;
   - `python scripts/ux_check.py OUT`.

## Next (Phase 2 of UX_PLAN.md, not started)
1. **P2.1:** the trust page, "What DocsDue does and does not do".
2. **P2.2:** favicon, social card and wordmark from `product.NAME`, plus print styles for the proof chain.
3. **P2.3:** the phone layout: a bottom tab bar and a bottom action bar.
4. **P2.4:** undo, for local actions only.
5. **P2.5:** the checklist item shown beside each line of the chase message.
6. **Then:**
   - landing hero L1–L3 (one legible real finding);
   - the staff screens to `product.NAME`;
   - zoom in the page viewer;
   - the pilot form tweaks.
