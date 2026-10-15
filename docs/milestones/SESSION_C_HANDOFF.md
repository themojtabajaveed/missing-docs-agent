# Session C handoff: staff-screen naming and review

**Stop point:** all three phases are done.
- Phase 1: PR #25.
- Phase 3: PR #27.
- Phase 2: this file and `MERGE_READINESS.md`, in PR STATUS_PR.

Nothing was merged or deployed. No other session's branch was pushed to, and no PR was commented on.

## Branches and PRs (all off `main` `a18c25e`)

| Phase | Branch | PR | Head | State |
|---|---|---|---|---|
| 1. Staff screens read the one name constant | `claude/docsdue-c-rename-review` | #25 | `b5d1d3b` | Open. Full suite 1,367 passed, 0 failed; `verify-m0` PASS. |
| 2. Merge readiness of #16–#19 | `claude/docsdue-c-merge-readiness` | STATUS_PR | see the PR | Open. Docs only. |
| 3. Staff screen edge cases | `claude/docsdue-c-staff-hardening` | #27 | `a425a55` | Open. Full suite 1,349 passed, 0 failed; M6 24/24 and M8 26/26 planted defects caught. |

The harness's default branch for this session, `claude/admiring-gauss-kjis7z`, was not used. The founder named `claude/docsdue-c-rename-review`.

## What the next session needs to know
1. **One name constant.** `src/product.py` (`NAME`, `mark()`) is byte-identical on #21, #23 and #25 (blob `0fe648c`). If #21 changes that file before it merges, #25 should take #21's version.
2. **Patch B, for the M10 owner.** When #25 and the M10 stack meet, `src/public/app.py` `demo_shell()` needs patch B from `MERGE_READINESS.md`. It is outside Session C's files on purpose.
3. **Integration fixes, for the M10 owner, in one commit when syncing with `main`.** X1 (escapes, needed once #18 is in) and F3 (the staff `/review` "demo server" notice).
4. **One review conflict to resolve by hand.** #17 meeting #21: one `FastAPI(...)` line with `product.NAME` and `redirect_slashes=False`. Keeping both lines, or only one side, is wrong.

## Unfinished, or left for others
- **Session C's own scope:**
  - The review screen (`/review`) has the same edge cases that #27 fixed on `/staff`: a load failure stuck on "Loading", double submits, a raw 401, a raw "Failed to fetch", and ids put into API paths unchecked.
  - They were left alone because #16, #19, #20, #22, #24 and #26 all edit `review/app.js`. Do it after the M10 family is folded, on top of it.
- **Outside Session C's files:**
  - **F4:** `client_ip()` and the `X-Forwarded-For` layout; patch D is verified.
  - **F1:** bidi isolates in `pilot.CONTROL`, and the same gap in `src/intake/textlayer.py`.
  - **F2:** the retention wording.
  - **Docs and README:** they keep the old working title in prose. Docs are a find-and-replace (UX_PLAN C-15).
- **Could not be done here:**
  - the ClamAV suite, because this environment's egress policy blocks `database.clamav.net`;
  - Safari, Firefox and real screen readers.

## Where the evidence came from
Every number in `MERGE_READINESS.md` comes from a run on this machine, in throwaway worktrees: the full suites, `verify-m0` and `verify-m10`, the negative checks, the HTTP probes against uvicorn, the Chromium probes, and the trial merges with `git merge-tree`. Nothing from those worktrees was committed except these two documents.
