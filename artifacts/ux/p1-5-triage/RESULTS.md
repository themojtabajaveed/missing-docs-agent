# P1.5: triage that ends, and deadlines in every row (R5, with Q1 and Q10)

Commits under test: `1741a5c`, then the head `f4795b4`, on clean checkouts.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (234 s, on `f4795b4`). 38/38 planted defects caught, including the new "the queue never says it is done". |
| `make verify-m9` | **PASS** (302 s, on `f4795b4`). 28/28. The first run on `1741a5c` gave **27/28** for a real reason: the rows said "new today" themselves and skipped `ageShort()`, so the planted defect "an age of zero reads as 0d" no longer reached the row the test reads. `f4795b4` makes `ageShort()` own the wording, and the rows use it. |
| M9 and M10 browser tests | 32 passed. |
| `scripts/ux_check.py` (after) | Queue and clients at 1440, 1024 and 390 px: 0 serious or critical axe violations; every Tab stop has a visible focus and is never hidden. |
| Screenshots | `before/` is #35 and `after/` is this PR: demo-queue at three widths. |

**What changed:**
- **Rows read** "due 7 Nov 2026 (24 days)", "Overdue since 7 Oct 2026" or "due today", then "6 days at this stage" or "new today".
- **The owner's initials carry the full name.**
- **Row text is 14 px for the name and 13 px for the detail** (the detail was 11.2 px).
- **With nothing needing a decision**, the queue says "Nothing needs a decision.", followed by what is ready, waiting and being read, and the next deadline. With no jobs at all, it says that.
- **An empty filter offers "Show every job".**
- **Plain words** replace the developer phrases ("Split triage…", "Computed now…", "Selected 05 / 20").
- **The VAT due-date rule is stated once**, with "check the client's own HMRC deadline".

**Could not be verified here:** Safari, Firefox, real phones and screen readers.
