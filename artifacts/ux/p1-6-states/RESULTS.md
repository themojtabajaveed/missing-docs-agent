# P1.6: honest states (R6)

Commit under test: `6b7fbfb`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (237 s). 39/39 planted defects caught, including the new "a failure does not say whether anything was lost". |
| `make verify-m9` | **PASS** (305 s). 28/28 planted defects caught. |
| New M10 browser test (390 and 1280 px) | A job outside the dataset; a server error (served by interception), then Try again works; offline, then back online; axe. |
| `scripts/ux_check.py` (after) | Queue and review at three widths: clean. |
| Screenshots | `before/` is #36 and `after/` is this PR: `not-in-demo`, `server-error` and `offline` at 1440, 1024 and 390 px. |

**What changed:**
- **A failed load shows one block** covering what happened, whether anything was lost and what to do, with "Try again" and "Back to the queue".
  - What happened: "The server could not answer this time (error 500)."
  - Whether anything was lost: in the demo, "Nothing in the demo is saved, so nothing is lost"; on the staff screen, "each decision is saved the moment you make it".
- **A job outside the demo dataset says exactly that.**
- **A 401 on the staff screen** says the sign-in has ended.
- **Offline is announced.** No request is attempted while offline, and coming back online refreshes the screen and says so.

**Could not be verified here:** a real flaky network (the browser's offline switch was used); Safari and Firefox.
