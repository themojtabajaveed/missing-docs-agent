# P1.3: instant response (R3)

Commit under test: `0fdcc00`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (174 s). 35/35 planted defects caught, including the new "moving through the queue rebuilds the whole list". |
| `make verify-m9` | **PASS** (299 s). 28/28 planted defects caught. |
| Browser suites | M8, M9 and M10 browser tests and site tests: 79 passed. |
| Keypress at 600 jobs (`keypress_600_jobs.json`) | Median **62 ms → 1.3 ms**, p90 **194 ms → 2 ms**, max **260 ms → 2.8 ms**. An earlier run on the same commits gave 64 → 1.4, 94 → 3.8 and 131 → 5.1. |
| `scripts/ux_check.py` (after) | Queue and review at 1440, 1024 and 390 px: 0 serious or critical axe violations; every Tab stop has a visible focus and is never hidden. |
| Screenshots | `before/` is #24 and `after/` is this commit. They look the same by design: the change is in how fast the screen responds, not how it looks. |

**What changed:**
- **Two rows, not the list.** J, K and a click change only the old and new rows, plus the detail pane.
- **Neighbours load while idle.** The jobs either side are fetched in idle time.
- **No loading line under a second.** The evidence and draft pages keep the current view until the next one is ready, and the page is marked busy meanwhile. The demo's 3-second wake-up notice is unchanged.
- **Rows use `content-visibility: auto`,** so off-screen rows cost nothing to draw but stay in the page for find and screen readers.

**Could not be verified here:**
- Paint time on real devices: the figures above are script time in Chromium.
- Safari and Firefox.
