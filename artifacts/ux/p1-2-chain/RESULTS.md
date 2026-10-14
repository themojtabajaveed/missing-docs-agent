# P1.2: the proof chain on every item (R2)

Commits under test: `f3f156c`, then the head `91c8c4c`, on clean checkouts.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (170 s). 34/34 planted defects caught, including the new "the queue shows no proof chain". |
| `make verify-m9` | **PASS** (305 s, on the head `91c8c4c`). 28/28 planted defects caught. The first run on `f3f156c` reported 27/28 because one pattern in the negative check had gone stale (the draft card's reason line gained an id); `91c8c4c` updates the pattern, and verify-m10 was re-run there too: **PASS**, 34/34. |
| Browser suites | M8 hand-off, M9 review, M10 public and the site tests: 78 passed. |
| `scripts/ux_check.py` | Queue and draft at 1440, 1024 and 390 px, before and after. 0 serious or critical axe violations; every Tab stop has a visible focus and is never hidden. |
| Screenshots | `before/` is #22 and `after/` is this commit: demo-queue and demo-draft at 1440, 1024 and 390 px. |

**What changed on screen:**
1. **The queue's detail shows the latest draft's proof chain in one line:** Drafted · Approved · Opened in Gmail · Reported sent. Each step is marked done or not yet. The status reads "Reported sent with changes" or "Approval no longer valid" where that applies. Who and when are added once the chain has loaded. A job without a draft says so.
2. **The draft page opens with one sentence on where the message stands,** for example "Approved by Reviewer Alder on 12 October 2026 at 12:50. Not opened in Gmail yet."
3. **The proof chain keeps the full SHA-256 fingerprint.** It is now labelled and grouped in fours so it can be read aloud; the raw value is in `data-sha256`.
4. **Times are shown in UK time** (GMT or BST), 24-hour. The API gives UTC; before this change the screens showed UTC as if it were UK time.
5. **The disabled Approve and Gmail buttons are tied to the sentence that says why** (`aria-describedby`).

No approval, fingerprint, staleness or hand-off rule changed, and the demo still sends only GET requests.

**Could not be verified here:** Safari, Firefox and real phones (Chromium only); real screen readers.
