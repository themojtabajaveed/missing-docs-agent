# P1.1: evidence beside every issue (R1)

Commit under test: `244408f`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (151 s). 33/33 planted defects caught, including the new "a finding gives no reason". |
| `make verify-m9` | **PASS** (326 s). 28/28 planted defects caught. The M9 browser tests now check the new labels and order. |
| Browser suites | M8 hand-off, M9 review, M10 public and the site tests: all pass. |
| `scripts/ux_check.py` | Review and queue at 1440, 1024 and 390 px, before and after. 0 serious or critical axe violations (WCAG 2.2 A/AA); every Tab stop has a visible focus and is never hidden. |
| Screenshots | `before/` is #21 and `after/` is this commit: demo-review and demo-queue at 1440, 1024 and 390 px. |

**What changed on screen** (demo-review):
1. **Why, in one sentence, with the numbers:** "The invoice is dated 14 March 2025, 474 days before the quarter starts (1 July 2026)." If nothing was flagged, it says so.
2. **Provenance, not a made-up confidence score** (the system has no confidence figures): "Read from page 1, in the document's own words; the words were checked against the document's text." When nothing could be read, it says that instead.
3. **The documents for the item, each with its verdict.** Direction-override characters in file names are shown as �, and long names are cut in the middle.
4. **Outcome labels, with the risky verbs apart:**
   - "Confirm and exclude document" is the primary, on the right;
   - "Correct the date…" is the secondary;
   - "Dispute the date…" / "Accept anyway…" / "Reject document…", "Waive item…" and "Not applicable…" are in a quiet group on the left.
   - The actions, reason forms and API calls are the same.
   - At 390 px the primary is bottom-most.
5. **The document beside the finding from 1024 px.** Before, it stacked below 1100 px. On a phone, the page reads finding, then document, then chase facts.

**Could not be verified here:** Safari, Firefox and real phones (Chromium only); real screen readers.
