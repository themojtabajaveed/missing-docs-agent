# P2.2: identity and print (R12)

Commit under test: `ee51395`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (261 s). 41/41 planted defects caught. |
| `make verify-m9` | **PASS** (297 s). 28/28 planted defects caught. |
| Site and browser tests | The favicon is the monogram of `product.NAME`: a plain SVG with no script or link, linked from every page and the demo shell. Page metadata is present, with no `og:image`. A draft printed to PDF keeps the message, the proof chain with its full fingerprint and the demo label, and drops the rail and buttons. |
| Files | `after/favicon.svg` (generated from the constant); `after/draft-print.pdf` (a ready-to-send draft printed to A4 by Chromium). |

**Why no picture card.** `og:image` was left out on purpose: a picture card is where a fake logo or badge would creep in. Links shared in email or chat show the page title and the honest description.

**Could not be verified here:** printing from Safari or Firefox; how real mail and chat apps render the link preview.
