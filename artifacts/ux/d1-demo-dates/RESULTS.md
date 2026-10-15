# D1 demo data: realistic VAT deadlines, overdue marked

Commit under test: `c16a41b`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (144 s). 31/31 planted defects caught, including the new "an overdue job looks like any other open job". |
| `make verify-m9` | **PASS** (308 s). The dense demo was run twice: 20 jobs, every lane, identical runs. 28/28 planted defects caught. |
| `scripts/ux_check.py` | axe 4.10.3 (WCAG 2.0, 2.1 and 2.2 A/AA plus best practice) and a Tab walk on landing, queue, clients and review at 1440, 1024 and 390 px. 0 serious or critical violations, and every stop has a visible focus and is never hidden, before and after (`before/ux_check.md`, `after/ux_check.md`). One moderate best-practice finding remains on every page, before and after: the demo banner sits outside a landmark (`region`). It is fixed in P1.7. |
| Screenshots | `before/` is the UX branch (#19); `after/` is this commit. Both cover landing, demo-queue, demo-clients and demo-review at 1440, 1024 and 390 px. |

**What changed on screen.** Before, 11 of the 20 jobs were due before the dataset's own date (14 Oct 2026) and were shown as plain open jobs.

After:
- Three jobs are genuinely late, and each one says so in words, in the blocked colour:
  - its row reads "Overdue since 7 Oct 2026";
  - its detail reads "Overdue: VAT was due 7 October 2026, 7 days before this dataset's date.";
  - the clients list reads "overdue since …".
- Every other open job says "VAT due in 24 days" or "VAT due in 54 days, counted from this dataset's date".
- Periods are named by their months ("VAT Jul–Sep 2026").

**Could not be verified here:** Safari, Firefox and real phones (only Chromium is installed); real screen readers.
