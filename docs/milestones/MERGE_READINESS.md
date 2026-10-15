# Merge readiness: the open PRs, as of 15 Oct 2026

**Reviewer:** Session C (staff-screen naming and review). **Branch:** `claude/docsdue-c-merge-readiness`.

**Rules kept:**
- Nothing was merged.
- Nothing was pushed to another session's branch, and no PR was commented on.
- Every trial merge, patch and probe below ran in throwaway worktrees on this machine.

**What DocsDue is:** a demo on synthetic data. It is not deployed and not production-ready, and the system never sends email.

**Scope:**
- **In depth, with a verdict:** #16, #17, #18 and #19.
- **Placed in the merge order, with the cross-PR checks run on them but not reviewed line by line:** #20, #21, #22, #23, #24 and #26, which opened while this review ran, and Session C's own #25 and #27.
- **Added 15 Oct (section 3, X5):** Session A's UX phase 1–2 stack, #34 to #43, and Session B's stack, #29 to #33. Placed and merge-checked; not reviewed line by line.

**Review heads:** #16 `9d3ccac`, #17 `7b7ef11`, #18 `5f1163e`, #19 `b5109c8`, #20 `c2f4cfa`, #21 `864b52b`, #22 `031b235`, #23 `2ae8c75`, #24 `b6d7d6c`, #25 `b5d1d3b`, #26 `394ebf0`, #27 `a425a55`. Added 15 Oct: #26 `9240cad` (updated since), #29 `d424b6c`, #30 `66405d0`, #31 `9af8d00`, #32 `a37f4cd`, #33 `f14f895`, #34 `20e488f`, #35 `cd2b64f`, #36 `8d13a37`, #37 `06083d9`, #38 `085bc06`, #39 `a0a21a5`, #40 `e8c4c71`, #41 `ec36cfd`, #42 `b0f01c2`, #43 `ad40395`.

## 1. Verdicts

| PR | Base | Verdict | Must happen first |
|---|---|---|---|
| **#18** Hygiene: hashed runtime lock, invisible characters as escapes | `main` | **Ready. Merge first.** | Nothing. Its new test will expose X1 in the M10 stack, which is the point of it. |
| **#17** M10 review fixes | #16 | **Ready.** Merge it into #16's branch before anything else lands there. | Nothing. When it meets #21 (X3), resolve the conflict by hand into one `FastAPI(...)` line. |
| **#19** UX craft pass | #16 | **Ready**, once #17 is in #16's branch. | Resolve X3: two "keep both sides" conflicts. |
| **#16** M10 public demo | `main` | **Not as it stands.** Merge it only as the folded M10 branch (section 4), after the integration commit. | #17 in first (security). Then, in one commit while syncing with `main`: **X1** (escapes), **X2** (the demo shell after the rename) and **F3** (the staff screen's "demo server" notice). F4 is recommended before any deploy. |

**Why not #16 alone:**
- **It ships a Host-steered, downgrading redirect.** Probed here: `GET /demo/` with `Host: evil.example` answers `307 Location: http://evil.example/demo`. #17 fixes it.
- **It fails `main`'s tests once #18 is in** (X1).
- **It tells real staff users about a "demo server"** (F3).

## 2. What each PR's tests did here

This environment's egress policy blocks `database.clamav.net`, so ClamAV has no signatures here. `tests/test_scanner_clamav.py` (7 tests) fails the same way on `main`, so the full-suite runs below exclude it. All other tests ran, against real PostgreSQL 16 and Chromium.

| Branch | Full suite | Milestone gate |
|---|---|---|
| `main` `a18c25e` (baseline) | 1,342 passed, 6 xfailed; the 7 ClamAV tests fail for the environment | — |
| #18 `5f1163e` | **1,344 passed, 0 failed** | #18's escape rewrite matches exactly the same code points as before (all 1,114,112 checked) |
| #16 `9d3ccac` | All of #16's commits are inside #19's branch (next row) | `make verify-m10` **PASS**: 38 + 6 + 6 tests, lifecycle 29 steps, **30/30** planted defects |
| #17 `7b7ef11` | **1,405 passed, 0 failed** (it contains all of #16) | `make verify-m10` **PASS**: 50 + 7 + 6 tests, lifecycle 29 steps, **36/36** planted defects |
| #19 `b5109c8` | **1,393 passed, 0 failed** | `make verify-m10` **PASS**: 39 + 6 + 6 tests, lifecycle 29 steps, **30/30** planted defects |
| #25 `b5d1d3b` (Session C) | **1,367 passed, 0 failed** | `make verify-m0` **PASS** (526 offline); all 374 audit plant sites match `main` |
| #27 `a425a55` (Session C) | **1,349 passed, 0 failed** | M6 negative check **24/24**, M8 **26/26** |

## 3. Cross-PR breakages

Each PR is green on its own. These appear only when PRs meet. X1 to X3 were reproduced here; X4 is a check that came out clean.

### X1. #18 against every M10 branch: invisible characters in source (blocking)
- **What fails:** #18 adds `tests/test_lockfiles.py::test_no_source_file_hides_invisible_or_bidirectional_characters`. In a scratch merge of #18 into the M10 stack, it fails on:
  - **`src/public/pilot.py:15`**: the `CONTROL` class holds seven literal characters, U+200B, U+200F, U+202A, U+202E, U+2060, U+2064 and U+FEFF;
  - **`tests/test_public_site.py:200`**: a literal U+200B in a fixture.
- **Where it persists:** on #16, #17, #19, #20, #21, #22, #23, #24 and #26.
- **Fix (verified):** write them as escapes; the matched code points are unchanged. See patch A.

### X2. Session C's rename (#25) against the public demo shell (blocking once both are in)
- **The coupling:** `demo_shell()` in `src/public/app.py` builds the public demo by find-and-replace on the staff review shell's **old** title (`<title>Missing-Docs: review</title>`) and mark (`M/D`).
- **After #25:**
  - the shell carries `{{product}}` slots instead;
  - the demo's start-up self-check refuses to start ("the review shell changed"). That fails closed, which is good;
  - #25's guard flags the old-title strings left in `demo_shell()`.
- **Measured** on #21's head merged with #25, running `test_product_name`, `test_staff_name`, `test_public_site` and `test_dashboard`:
  - **55 failed, 14 passed** without the fix;
  - **69 passed** with it.
- **Fix (verified):** 4 lines in `demo_shell()`. See patch B.
  - The patch also adds the footer phrase to the must-list. Today only 3 of the 4 replacements are checked, so a reworded staff footer would silently put "runs on this machine only" on the public demo.
- **The constant is shared:** `src/product.py` is **byte-identical** on #21, #23 and #25 (blob `0fe648c`). Whichever merges second has no conflict in that file, and there is one name constant.

### X3. Textual conflicts inside the M10 family (resolve by hand, not mechanically)

| Pair | Files | Resolution |
|---|---|---|
| #17 + #19 | `src/public/app.py` (`READY_TTL` next to `STATIC_TYPES`), `tests/test_public_site.py` (both append tests) | Keep both sides. #19's description mentions only the first file. |
| #17 + #21 (and so #17 + #22 or #24) | Also `create_public_app()`: #17 adds `redirect_slashes=False` and #21 changes the title | **Not "keep both".** Keeping both gives two `app = FastAPI(...)` lines, and the second silently wins. Keeping only #21's side drops the redirect fix. Write **one** line: `FastAPI(title=f"{product.NAME} public demo", docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)`. Both wrong resolutions are caught by tests: `test_product_name` (a typed name) and `test_a_trailing_slash_is_not_redirected…`. |
| #23 + #17 | `src/public/pages.py` (the privacy sentence) | Session D's call |
| #23 + #19…#24 | `Makefile`, `src/public/app.py`, `src/public/pages.py`, `tests/test_public_site.py` | Session D rebases #23 onto the folded M10 branch |

**Clean with everything:** #18, #25 and #27 merge cleanly with every other open PR, and with each other, including A's stack head (#43). #26 was clean until A's #35 opened; see X5.

### X4. #26 (Session B) and the rename
Clean with #25 and #27; checked here as well as in #26's own description. #26 adds two lines to `review/index.html`'s `<head>` and two entries to `review_pages.ASSETS`. Neither touches the title or mark lines that #25 changed.

### X5. Two UX stacks build the same features (added 15 Oct)
Session A and Session B each built UX phase 1–2 from the same plan (`UX_PLAN.md`), on separate stacks:
- **A (`claude/magical-curie-j3415s-ux-*`):** #19 → #20 → #21 → #22 → #24 → **#34 → #35 → #36 → #37 → #38 → #39 → #40 → #41 → #42 → #43**, a single line on top of #24.
- **B (`claude/docsdue-b-ux2-*`):** #26 → #29 → #30 → #31 → #32 → #33, based directly on #16, without #19 to #24.

**Where they overlap:**

| Feature | A | B | Measured here |
|---|---|---|---|
| Single-key shortcuts can be switched off (WCAG 2.1.4) | **#35**: an off switch in `review/app.js`, kept in `localStorage` key `mda.single-key-shortcuts` | **#26**: new `keys.js`, with off **and** remap to Alt, kept in `docsdue.keys` | #35 + #26: conflict in `review/app.js` |
| Ctrl/⌘ K command palette and `?` shortcut sheet | **#35** (in `app.js`) | **#29**: new `palette.js` | #35 + #29: conflict in `review/app.js` |
| Print: the message and proof chain on paper | **#40** (P2.2) | **#33**: new `print.css` | — |
| Phone layout: bottom tab bar | **#41** (P2.3) | **#32**: new `phone.css` | — |
| Undo for local actions only | **#42** (P2.4) | **#31**: new `states.js` | — |
| Edge states: offline, did not load, sign-in ended (not in the brief, but the same kind) | **#37** (P1.6) | **#30**: new `states.js` | — |

**Stack heads:** A's #43 and B's #33 conflict in one file, `review/app.js`, with **5 conflict regions**. B merges cleanly with A up to #24, so every conflict comes from the overlap above. If both were merged, the screen would have two keyboard handlers for `?` and Ctrl K, and two storage keys for one setting.

**Recommendation: merge A's stack as the trunk. Do not merge B's overlapping PRs (#26, #29, #30, #31, #32, #33) as they stand.** Why:
1. **A is the line everything else already sits on.** It runs straight from #24 (P1.1 and P1.2, #21's name constant, #20's dates) through P2.5. B is based on bare #16. Taking B would mean rebasing it onto #24 *and* cutting #35, #37, #40, #41 and #42 out of the middle of A's line. #36, #38, #39 and #43 sit on top of them, so each would need rebasing as well. Taking A means closing B's PRs and nothing in A has to move.
2. **A merges cleanly with the rest.** A's head is clean with #18, #25 and #27. Its only other conflicts are X3 (#17) and #23, which are already in the plan.
3. **Both meet WCAG 2.1.4.** The criterion is met by "turn off" alone, and both stacks have an off switch on every screen.

**What B has that A lacks:**
- remapping a shortcut to Alt;
- its keyboard, phone, print, undo and states code in separate modules, each with its own browser test file.

Neither is required. If the founder wants them, port them **onto A's head** as small follow-up PRs, not as merges of B's branches.

**Not compared:** the two implementations were not reviewed line by line for quality. If the founder prefers B's design, the cost is the rebase work in point 1, not a defect in A.

**Conflict plan:**
1. Merge A's stack in order, as section 4 says.
2. Session B closes #26, #29, #30, #31, #32 and #33 with a pointer to the A PR that covers each, so nothing is lost silently.
3. Optional follow-ups by Session B, each a small PR on A's head that extends A's single key handler (never a second handler):
   - Alt remapping;
   - anything in #30's states that #37 lacks. #30 lists right-to-left names, reduced motion and forced colours; check them against #37 and #38 first.
4. **One storage key for the shortcut setting.** After step 1 it is A's `mda.single-key-shortcuts`. Whichever key survives is the one the cookies and privacy wording in #23 must name. Session B noted this on #26 for `docsdue.keys`.
5. **Still open on both stacks:** X1 (`pilot.py:15`) and F3 (`slow()` on the staff screen) are present on #43 and on #33. The integration commit in section 4 fixes them whichever stack lands.

## 4. Ordered merge list

1. **#18 → `main`.**
2. **#25 → `main`** (Session C: staff screens read `product.NAME`).
3. **#27 → `main`** (Session C: staff screen edge cases).
4. **Fold the M10 family into #16's branch** (`claude/magical-curie-j3415s`). This is the owners' job, bottom-up:
   1. #17.
   2. #19, resolving X3 by keeping both sides.
   3. #20, then #21. #21 needs the one-line `FastAPI(...)` resolution from X3.
   4. #22, then #24.
   5. A's UX phase 1–2, in order: #34, #35, #36, #37, #38, #39, #40, #41, #42, #43. #35 already contains #34's work, and so on up the line.
   6. **Not B's overlapping PRs** (#26, #29, #30, #31, #32, #33): see X5 for why, and for how to port what only B has.
   7. #23 (Session D), rebased onto the folded branch.
5. **Integration commit on #16's branch**, done by the M10 owner while syncing with `main` (which now has #18, #25 and #27), as one commit:
   - patch A (X1);
   - patch B (X2);
   - patch C (F3);
   - patch D (F4), recommended before any deploy.

   Then run the full suite and `make verify-m10`.
6. **#16 → `main`.**

The rehearsal in section 5 covers the order up to #24. #34 to #43 were merge-checked (clean with #18, #25 and #27; X3 with #17 as before) but not run through the full suite here.

Steps 1 to 3 are small, independent and green. Doing them first keeps every session inside its own files: the M10 owner absorbs X1 and X2 once, in a sync it has to do anyway.

**The other order:** merging the M10 family first works too. #25 would then have to carry patch B, which is in `src/public/` and outside Session C's files. That needs the founder's explicit go-ahead.

## 5. Rehearsal of the order (scratch only, never pushed)

**What was merged:** a throwaway branch with #24's head (which contains #16, #19, #20, #21 and #22), then #17, #18, #25 and #27.
- The X3 conflicts were resolved as section 3 says, including the single `FastAPI(...)` line.
- Patches A, B and C were applied.
- #23 is left out: its conflicts with the UX stack are Session D's to resolve.

**Results:**
- **Full suite: 1,450 passed, 6 xfailed, 0 failed** (13 min 53 s; the ClamAV suite is excluded, as in section 2). The order works end to end once the three integration patches and the one-line `FastAPI(...)` resolution are in.
- **Planted-defect sites (all audits):** 414 checked. All but 5 found exactly once; those 5 are the same pre-existing multi-occurrence sites as on `main`.

## 6. Findings, ranked

| # | Where | Severity | Finding | Evidence | Fix |
|---|---|---|---|---|---|
| P1 | #16 | Medium (fixed by #17) | A forged `Host` steers the trailing-slash redirect and downgrades it to `http://` | Probe on #16: `/demo/`, `/pilot/`, `/privacy/` and `/v1/me/` → `307 Location: http://evil.example/…`. On #17: 404, no `Location`. | #17 |
| F3 | #16 (also #19, #22, #23, #24, #26) | Medium-low: a staff screen says something untrue | `slow()` in `review/app.js` wraps every API call, not only the demo's. On the **real staff `/review`**, any call slower than 3 s shows "Waking up the demo server, this can take about a minute…". #19 styles it as a pulsing notice. | Chromium probe, staff `/review` (no demo meta tag), one answer held 4.5 s. On #16 the status line read exactly that sentence; on `main` it was empty. The view's next message replaces it afterwards. | Patch C: `if (!DEMO) return promise;` |
| F4 | #16, #17 | Low-medium, conditional on the proxy | `client_ip()` reads the **first** `X-Forwarded-For` header line. If the edge adds its own line instead of appending to the visitor's, the visitor picks their own rate-limit bucket. The docstring says they cannot. | Real HTTP, `MDA_TRUST_PROXY=1`. Two lines, the visitor's varying: 70 × 200, 0 × 429. One combined line: 60 × 200, 10 × 429. With patch D, two lines also give 60 × 200, 10 × 429. Render's layout is unobserved (#17's finding G). | Patch D: read the last line |
| F1 | #16 | Low | `pilot.CONTROL` omits U+2066–U+2069, the bidi isolates used in "Trojan Source". Pilot-form text can carry them to the operator's terminal (`public.pilot list`) and to the CSV. The same gap is in `src/intake/textlayer.py` on `main` (document text). | Reading against #18's `INVISIBLE` class | Add `⁦-⁩` (patch A's line could carry it, if the owner wants a behaviour change) |
| F2 | #16, #17 | Low: truthfulness | The privacy notice says a request is kept "up to 12 months … then it is deleted". Deletion is a manual `purge`, run "at least monthly" (`docs/DEPLOY_DEMO.md`), so a request can live about 13 months. | Reading | Purge with `--older-than-days 335` monthly, schedule it, or reword |
| I1 | #17 | Info | `/readyz`'s 15 s cache can be refreshed twice by concurrent requests (no lock). This is bounded and harmless. `sslmode=require` encrypts but does not verify the server certificate. | Reading | Optional: `verify-full` with the provider's CA |

**Checked and holding** (probes on #16 and #17 over real HTTP, unless stated):
- **Headers:** all nine public pages carry CSP, HSTS, `nosniff`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy`, COOP, CORP and `Cache-Control`, and none sets a cookie.
- **Methods:** HEAD works, and OPTIONS, TRACE, PUT, DELETE and PROPFIND get 405.
- **Writes:** a write to `/v1/*` gets 403 "Demo only".
- **Body size:** a 20 KB body with `Content-Length` gets 413. A 24 KB chunked body to an open form also gets 413.
- **Traversal:** five traversal paths get 404.
- **Rate limits:** a 429 carries `Retry-After`, and a spoofed `X-Forwarded-For` is ignored while proxy trust is off.
- **SSRF:** the public app makes no outbound request; its only connection is the operator's `DATABASE_URL`.
- **Database:** `SECURITY DEFINER` functions with a fixed `search_path`, and the app role can add and count but never read.
- **Secrets:** every added line of #16, #17, #18, #19 and #20 was scanned for 14 secret patterns. Two hits, both harmless: the `.env.example` placeholder, and the `hunter2` canary in `tests/test_public_site.py`, which proves `/readyz` never leaks the database URL.

## 7. Honesty of the public copy

**Pages read:**
- landing, pilot form, privacy notice and error pages: #16 and #19;
- the legal pages: #23.

**Holds:**
- "Not production-ready" appears only as a disclaimer.
- "The system never sends email" matches the code. M7's only transport is a loopback test fake, and the public demo refuses every write.
- There are no customers, testimonials, certifications or compliance claims.
- #23 says "Nothing is for sale here, so there is nothing to refund", and labels every legal page "Draft: not yet reviewed by a solicitor".

**Needs fixing:**
- F3: the staff screen talks about a "demo server".
- F2: the retention wording.
- F4: the `client_ip` docstring overclaims.

## 8. Patches (for the owning session to apply; not applied anywhere)

**A. X1** (`src/public/pilot.py:15`, `tests/test_public_site.py:200`): the same code points, written as escapes.
```diff
-CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f<7 literal invisible characters>]")
+CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f​-‏‪-‮⁠-⁤﻿]")
-    r = post(c, good(c, name="  Adá Lovelace<U+200B>  ", message="Line one\r\nLine two"))
+    r = post(c, good(c, name="  Adá Lovelace​  ", message="Line one\r\nLine two"))
```

**B. X2** (`src/public/app.py`, on #21's version; on #20 and earlier, keep the literal title and `+ as_of_meta` as they are):
```diff
-from api import review_pages
+from api import review_pages, shells
@@ def demo_shell(built_at: str | None) -> bytes:
-    html = REVIEW_SHELL.read_text()
+    html = shells.fill(REVIEW_SHELL.read_bytes()).decode()             # the staff review shell, its {{product}} slots filled
@@
-    out = (html.replace("<title>Missing-Docs: review</title>", f'<title>{n} demo: review queue</title>\n<meta name="mda-demo" content="1">' + as_of_meta)
+    out = (html.replace(f"<title>{n}: review</title>", f'<title>{n} demo: review queue</title>\n<meta name="mda-demo" content="1">' + as_of_meta)
                .replace('<div class="shell">', banner + '<div class="shell">', 1)
-               .replace('<p class="mark" aria-label="Missing-Docs">M/D</p>', f'<p class="mark" aria-label="{n}">{escape(product.mark())}</p>')
                .replace("Synthetic demo data · runs on this machine only · …", "Synthetic demo data · nothing is saved or sent · …"))
-    for must in ('name="mda-demo"', pages.BANNER, f"{n} demo"):
+    for must in ('name="mda-demo"', pages.BANNER, f"{n} demo", "nothing is saved or sent · the system never sends email"):
```

**C. F3** (`src/api/static/review/app.js`):
```diff
   async function slow(promise) {
+    if (!DEMO) return promise;                                          // only the public demo sleeps between visitors
```

**D. F4** (`src/public/limits.py`, `client_ip`):
```diff
-        for k, v in scope.get("headers") or []:
-            if k == b"x-forwarded-for":
-                last = v.decode("latin-1").split(",")[-1].strip()
-                if last and len(last) <= 45 and all(ch in "0123456789abcdefABCDEF.:" for ch in last): return last
+        lines = [v for k, v in scope.get("headers") or [] if k == b"x-forwarded-for"]
+        if lines:                                                          # the LAST line's last entry: the one the proxy added, however it adds it
+            last = lines[-1].decode("latin-1").split(",")[-1].strip()
+            if last and len(last) <= 45 and all(ch in "0123456789abcdefABCDEF.:" for ch in last): return last
```

## 9. Not verified here
- **ClamAV:** its 7 tests on any branch, because signatures cannot be downloaded in this environment.
- **Hosting:** anything about a real host, such as Render's `X-Forwarded-For` layout (F4), slow clients or the cold start. pgbouncer was not re-run; that relies on #17's own report.
- **Clients:** Safari, Firefox, real phones and real screen readers. Only Chromium is installed.
- **Depth:** #20 to #24 and #26 are placed and merge-checked here, not reviewed line by line.
