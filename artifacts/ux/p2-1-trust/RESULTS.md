# P2.1: the trust page (R10)

Commit under test: `9ac592e`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (255 s). Tests 44, 6 and 20; 41/41 planted defects caught, including the new "the trust page drops 'It never sends email.'". |
| verify-m9 | Not re-run. This PR changes only the public pages (`pages.py`, `public.css`, a route), not the review screen. |
| Site test | The page's sentences; the links from the home, privacy and pilot pages; and its logging sentence matched to the one request log line in `src/public/app.py`. The banner, header and no-inline-script checks now cover `/trust`. |
| `scripts/ux_check.py` (after) | Landing, trust and privacy at three widths: clean. |
| Screenshots | `after/trust-*.png`; landing before and after. The footer and honesty box gain the link. |

Every sentence on the page was checked against the code:
- **logging:** the request log line in `app.py`;
- **the limiter:** `limits.py`, in memory only;
- **storage:** `db/public/0001_pilot_requests.sql`;
- **retention:** `settings.retention_days`;
- **no cookies or third parties:** the CSP and the M10 tests;
- **never sends:** the demo refuses writes, and the codebase's only mail transport is a loopback fake (ADR-013).

**Could not be verified here:** what Render's own access logs keep. The page says "may keep", and checking it needs a deploy (R53).
