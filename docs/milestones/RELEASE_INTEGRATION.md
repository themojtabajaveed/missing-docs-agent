# Release integration preview (`docsdue/release-integration`)

**Integration preview. Not for merge.**
- Nothing here goes into `main`.
- Nothing is deployed, and there is no DNS, publishing, payment, credit or secret.
- No existing PR branch was pushed to or changed.

Built by Session C on 15 Oct 2026, from the release merge list the user approved in principle (relayed by the orchestrator at 5:01 PM IST). It shows what the folded release looks like and whether it passes. Each PR still merges through its own review.

**Round 2 (same evening).** The founder answered the three flags ("go for the safest in all", 9:57 PM) and asked for the whole demo site to be ready to go live as a sample demo in one step (10:38 PM), both relayed by the orchestrator. This round:
- applies the answers (section "The founder's answers, applied");
- adds a visible work-in-progress banner to the legal pages, sets the contact to `hello@docsdue.uk`, and launches with the pilot form **off**;
- folds #48, the hands-on sample-only demo;
- provides the #27 fix as a patch;
- reruns the full acceptance (section "Round 2 results");
- ends with the go-live checklist. **Nothing in it has been executed.**

Legal wording is still a draft.

## How it was built

Every PR is a separate `--no-ff` merge commit (`Integration: fold #N …`), in this order:

1. **#16's branch** `9d3ccac`, as the base.
2. **#17** `7b7ef11`: clean.
3. **#19** `b5109c8`: X3. In `src/public/app.py` and `tests/test_public_site.py`, both sides were kept (`READY_TTL` next to `STATIC_TYPES`, and both blocks of appended tests).
4. **#20** `c2f4cfa`: clean.
5. **#21** `864b52b`: X3. The two `app = FastAPI(...)` lines became **one**: `title=f"{product.NAME} public demo"` plus #17's `redirect_slashes=False` and its comment. Checked after the rest of A's stack folded: there is still exactly one.
6. **#22** `031b235`, **#24** `b6d7d6c`, then **#34–#43**: all clean.
   - #34 `20e488f`, #35 `cd2b64f`, #36 `8d13a37`, #37 `06083d9`, #38 `085bc06`, #39 `a0a21a5`, #40 `e8c4c71`, #41 `ec36cfd`, #42 `b0f01c2`, #43 `ad40395`.
7. **#23** `2ae8c75`: conflicts in four files, each resolved as a union of both intents:
   - **`Makefile`**: the `test-public` list runs `test_product_name.py` **and** `test_public_legal.py`.
   - **`src/public/app.py`**: the demo footer keeps #23's legal links, and the must-list keeps A's `f"{n} demo"`, never a typed name.
   - **`src/public/pages.py`** (4 hunks):
     1. both imports (`product`, `business`);
     2. A's footer layout, plus #23's `business.footer_html()`;
     3. A's accessible consent markup, plus #23's `business.consent_label()`;
     4. `privacy()` removed, because #23 moved the privacy notice to `legal.py` (which also carries #17's host-access-log sentence), and A's `trust()` kept.
   - **`tests/test_public_site.py`**: the route-list assertion is the union of both apps' routes.
8. **#45** `982cf85`: the route list again, adding `/accessibility`.
9. **#46** `abe284e`: clean.
10. **Destined for `main` later**, included here only to test the combination: #18 `5f1163e`, #25 `b5d1d3b`, #27 `a425a55`, #28 `2884d9c` and #44 `77b83ac`. All clean.

11. **#48** `7d00abe` (round 2): the hands-on, sample-only demo. Four files conflicted textually, each resolved as a union of both intents, with no product decision taken:
    - **`Makefile`**: `test-public` runs `test_public_legal.py` (#23) **and** `test_sample_demo.py` (#48).
    - **`src/public/app.py` `demo_shell()`**:
      - #48's exact banner, Upload and Reset controls and sample meta, read through X2's `shells.fill()` with its `{n}: review` title;
      - the footer has #48's sentence plus #23's legal links;
      - the must-list holds both sides' checks;
      - `/trust` gets #48's cases (and no retention argument; see the answers).
    - **`src/public/pages.py`**:
      - `NOTICE_VERSION` stays `business.LEGAL_VERSION`, next to #48's `DEMO_BANNER` and `UPLOAD_REFUSAL`;
      - the old `pages.privacy()` stays removed (#23 moved it to `legal.py`; #48 had not changed it);
      - `trust()` is #48's. Its storage line is #48's sentence plus the shortcut-switch sentence, and the pilot line keeps the no-period wording.
    - **`tests/test_public_site.py`**: the route list is the union, with `/demo/cases.json`.

**Not folded:** Session B's #26 and #29–#33. They overlap A's #35 and #37–#42; see `MERGE_READINESS.md`, X5.

## Integration fixes (one commit each)

| Fix | What | Where |
|---|---|---|
| **X1** | Literal invisible and bidi characters written as escapes. The matched code points are unchanged (checked over all 1,114,112). | `src/public/pilot.py` (`CONTROL`), `tests/test_public_site.py` (one fixture) |
| **X2** | Patch B. The demo shell reads the staff shell through `shells.fill()` and replaces `<title>{n}: review</title>`. The old mark replacement is gone. The footer phrase joins the must-list. #40's favicon link and #23's legal links are kept. | `src/public/app.py` `demo_shell()` |
| **X3** | One `FastAPI(...)` line | Done while folding #21 (above) |
| **F3** | Patch C: the "Waking up the demo server" notice appears in the public demo only | `src/api/static/review/app.js` `slow()` |
| **F4** | Patch D: `client_ip()` reads the **last** `X-Forwarded-For` line | `src/public/limits.py` |
| **Maintenance assets** (accessibility audit F2, 2.5.8) | See the next section | `src/public/app.py`, `scripts/m10_audit.py`, `tests/test_public_site.py` |
| **M0 + #48** (round 2) | #48's `test_sample_demo_browser` needs Chromium, so it joins the browser suites outside the offline baseline. Its 15 tests failed there; they still run under `verify-m10` (`test-public-ui`) and the full suite. #48's own branch has the same gap. | `scripts/m0_audit.py` |
| **a11y audit + #48** (round 2) | The audit's demo-review and demo-draft states looked for the old dataset's not-delivered draft, which the sample cases do not have. They now use the sample's wrong-period case and DD-03's draft page, as #48 did for `ux_check.py`. | `scripts/a11y_audit.py` |

**Before and after X1, X2, F3 and F4,** running `test_lockfiles`, `test_product_name`, `test_staff_name`, `test_public_site` and `test_public_legal`:
- **77 failed, 27 passed** before. The public app refused to start ("the review shell changed"), and #18's hygiene test flagged `pilot.py` and `test_public_site.py`.
- **104 passed** after.

### Maintenance: its own stylesheet and fonts, nothing else
No ready-made patch existed. This one implements the orchestrator's proposal.

- **What gets through:** `maintenance_assets()` builds the allowlist at start-up from the registries.
  - Every stylesheet in the public static registry, today only `/static/public.css`.
  - The fonts those stylesheets name: the five woff2 files in `public.css`. Each must exist in the review screen's font registry, or start-up fails. No path is typed by hand.
- **The guard:** during maintenance, only **GET and HEAD** for those six paths are let through, and they still pass the method, rate-limit, body-size and header checks.
  - Everything else stays **503**, `/healthz` excepted: every page, the API, the form, other static files, the screenshots, `app.js`, the unreferenced mono font, the licence texts, the favicon, and any other method on the same paths.
- **Tests** (`tests/test_public_site.py`):
  - `test_maintenance_keeps_its_own_stylesheet_and_fonts`;
  - `test_maintenance_still_refuses_everything_that_is_not_the_pages_own_assets`;
  - `test_maintenance_assets_keep_the_rate_limit_and_the_body_cap`;
  - the existing `test_maintenance_closes_everything_but_the_health_check`, unchanged.
- **`scripts/m10_audit.py`:**
  - the maintenance matcher follows the new guard line, and the `client_ip` matcher follows F4;
  - **four new planted defects:** every `/static` path answers; the assets answer to any method; the page loses its stylesheet; the assets skip the rate limit.
  - All five maintenance defects were detected (`M10_NEG_ONLY=maintenance`: 5/5, control passes).
- **Re-checked in a browser:** the rendered maintenance page is part of `make audit-a11y` (see the results).

## The founder's answers, applied (round 2, commit `d1f0277`)
Every sentence below says what the code does, and the legal pages remain drafts.

### (a) Retention: each surface says only what happens
Nothing deletes a pilot request on a schedule (`python -m public.pilot purge` is run by hand), so no page promises a period.

| Surface | Before | Now |
|---|---|---|
| Privacy notice, "In short" | "…and keep it for up to 12 months." | "Nothing deletes it automatically; you can ask us to delete it at any time." |
| Privacy notice, "How long we keep it" | "Up to 12 months after you send it, and then it is deleted, together with our emails about it." | "There is no fixed period yet, and nothing deletes a request automatically: a request is deleted only when the operator deletes it by hand. You can ask us to delete yours at any time." |
| Privacy notice, lede and "The demo" | "The demo itself saves nothing about you." | "The demo uses sample data only, and this site keeps nothing you do in it." It also names the one thing kept on the visitor's own device (see c). |
| Pilot form, "What happens next" | "…kept for up to 12 months." | "Nothing deletes them automatically; you can ask us to delete them at any time." |
| Trust page, storage | "It is kept for up to N months." | "Nothing deletes it automatically: the operator deletes requests by hand." It also says "switched it on" next to "set up storage". |

- **What the form collects is unchanged:** name, firm, work email, an optional message and the consent tick (plus the time sent and the notice version, as before).
- **Code:** `Settings.retention_days`, which fed only the old wording, is removed. No deletion schedule was added.
- **Tests:** the privacy and trust tests now fail if a period ("N months", "kept for up to", "then it is deleted", "our emails about it") comes back.

### (b) "together with our emails about it": removed
- It is gone from "How long we keep it".
- The same promise in the consent-withdrawal sentence also went: "We then delete your request and our emails about it" is now "We then delete your request".

### (c) Cookies page matches #35's code (#35 unchanged)
- **Lede:** "This site sets no cookies. The one thing it can store on your device is a setting you choose in the demo, described below."
- **New item:** the demo's single-key shortcut switch keeps the visitor's choice (on or off) in local storage under `mda.single-key-shortcuts`, only once they use the switch. It is not sent to us, and clearing site data removes it. No other page or setting uses local storage, session storage or anything like them.
- **"Why there is no cookie banner"** now states facts only: no cookies, no analytics, tracking or advertising, and the one setting. It no longer argues that nothing needs consent.
- **The browser test** (`test_the_device_keeps_nothing_but_the_shortcut_switch_the_cookies_page_names`):
  - nothing is stored on any page or demo screen;
  - after the switch is pressed, exactly `{"mda.single-key-shortcuts": "off"}` is stored, with no cookie, session storage, IndexedDB or Cache Storage;
  - the script reads and writes local storage only through that key.

### Legal pages: visible work-in-progress banner, contact, blanks
- **Banner:** under each legal page's heading: "**Work in progress.** This page is a draft. It has not been reviewed by a solicitor, and it may change. Questions: hello@docsdue.uk."
  - It replaces the old inline "Draft" label, and stays until `business.LEGAL_REVIEWED` is set.
  - It appears on the legal pages only.
- **Contact:** `business.CONTACT_EMAIL = "hello@docsdue.uk"`, written only there. It is shown in every footer, the banner, the legal pages and the closed pilot page.
- **Email provider:** who hosts that mailbox is not recorded anywhere, so `EMAIL_PROVIDER` is now a blank (`None`).
  - The privacy notice says "held by the provider of that mailbox… That provider is not named here yet" rather than still naming Gmail.
  - A test fails if any provider name appears while it is blank.
- **Still blank, never shown:** postal address, VAT number, UK representative and company number.
- **`LEGAL_VERSION`** is `2026-10-15.1`.
- **No new legal claim was added.**

### Pilot form: off at launch
- `from_env` opens the form only for `DOCSDUE_PILOT_FORM=on` (unset means off), and `render.yaml` sets `"off"`.
- `/pilot` then says "Pilot requests are closed at the moment", with "To ask about a pilot, email hello@docsdue.uk" inside the notice.
- `/readyz` reports `pilot_form: switched_off`.

### Planted defects added to `negative-check-compliance` (25 → 29)
- a retention period promised again;
- the local-storage disclosure removed;
- a guessed email provider;
- the form on by default.

## #27's write-guard fix, as a patch (not pushed to #27)
- **The patch:** [`docs/milestones/patches/pr27-write-guard.patch`](patches/pr27-write-guard.patch), one commit made with `git format-patch`.
  - It is integration commit `6a24831` (`src/api/static/staff/app.js`).
  - It adds `test_staff_edge_browser` to the offline M0 denylist in `scripts/m0_audit.py`.
- **Checked against #27's head `a425a55`:**
  - `git apply --check` is clean;
  - with the patch applied, `test_staff_ui_browser`, `test_staff_edge_browser` and `test_handoff_ui_browser` passed **3 of 3 clean runs** (23 tests each).
  - A fourth run also passed. It is not counted: while it ran, the worktree was briefly switched to `a425a55` for the `git apply --check`.
- **To apply on #27's branch:** `git am docs/milestones/patches/pr27-write-guard.patch`.

## Round 1 results (head `c194f32`, before the answers and #48)

Head: `c194f32`.
- The full suite and `verify-m0`, `m6` and `m8` ran on `6a24831`. The only commit after it changes one matcher in `scripts/compliance_audit.py`, and the compliance checks were re-run after that commit.
- The other verify targets ran on `e9d9247`, before three later fixes, none of which touches their code: the M0 baseline list, the staff screen's write guard, and that matcher.

### Full suite: 1,492 passed, 6 xfailed, 2 failed, 6 errors (15 min 53 s, nothing excluded)

| Not passing | Count | Why | PR |
|---|---|---|---|
| `tests/test_scanner_clamav.py` | 1 failed, 6 errors | **Environment.** No ClamAV signatures: the egress policy blocks `database.clamav.net`. `main` fails the same way here. | none |
| `tests/test_public_legal_browser.py::test_no_page_or_demo_screen_stores_anything_on_the_device` | 1 failed | **Resolved in round 2** (cookie page reworded; the test now checks exactly what it says). Round 1: a real conflict, left for the founder. #23's cookie page says no page, the demo included, uses local storage. #35's shortcut switch stores `mda.single-key-shortcuts` in `localStorage` when a visitor turns shortcuts off or on. | #23/#45 against #35 |

### Verify scripts

| Target | Result | Detail |
|---|---|---|
| `verify-m0` | **PASS** | 585 offline tests, 0 failed. It failed on the first run; see "Fixed while integrating", item 1. |
| `verify-m1` | **PASS** | |
| `verify-m2` | **PASS** | Lifecycle passed; 66/66 planted defects caught |
| `verify-m3a` | **FAIL: environment only** | Intake 292 passed and upload faults 17 passed. `test-scanner` fails (no ClamAV signatures), so `make` stopped. Its negative check, run on its own, caught **53/53**. |
| `verify-m3b` | **FAIL: environment only** | 57 + 21 + 4 + 6 tests passed. The lifecycle aborts: "no ClamAV signatures". Negative check, run on its own: **48/48**. |
| `verify-m4` | **FAIL: environment only** | 227 + 26 tests passed. The lifecycle aborts: "no ClamAV signatures". Negative check, run on its own: **57/57**. |
| `verify-m5` | **PASS** | Lifecycle 45 steps; 39/39 |
| `verify-m6` | **PASS** | 24/24 |
| `verify-m7` | **PASS** | Lifecycle 37 steps; 26/26 |
| `verify-m8` | **PASS** | 26/26. It failed on the first run; see "Fixed while integrating", item 2. |
| `verify-m9` | **PASS** | Lifecycle 40 steps; 28/28 |
| `verify-m10` | **PASS** | 80 + 7 + 27 tests; lifecycle 29 steps; **60/60** planted defects, including the four new maintenance ones |
| `verify-compliance` | **FAIL: the flagged conflict only** | `test-compliance` 77 passed. `test-compliance-ui`: 2 passed, 1 failed (the local-storage conflict). Run on their own: negative check **25/25** and `compliance_audit.py verify` **PASS**, after the matcher fix in item 3. |
| `audit-a11y` | **Ran** | Every public page has 0 axe violations at 320, 390 and 1,280 px. **The maintenance page now has 0 violations, 0 failing small targets and 0 focus problems at all three widths** (accessibility audit F2). Still open, and not from this integration: `demo-queue` has **1 small target failing** at 390 and 1,280 px, and the demo screens list 1–2 axe items "to review". |

### Fixed while integrating (found by the runs above)
1. **`verify-m0`: four tests do not fit the offline baseline**, which is a network-isolated copy of the files, not a git checkout.
   - `test_product_name` (#21) and `test_public_legal` (#23) run `git ls-files`.
   - `test_public_legal_browser` (#23/#45) needs Chromium on loopback.
   - `test_staff_edge_browser` (Session C's own #27) needs PostgreSQL.
   - They are now excluded from the baseline in `scripts/m0_audit.py`. They run under `verify-m10`, `verify-compliance` and the full suite.
   - **#27 should carry its own line.** Its branch was not changed here.
2. **`verify-m8`: a real bug in Session C's own #27.**
   - #27's guard ignored a second request until the whole action had finished, including the refresh afterwards. So "Copy text" pressed right after "Open in Gmail" was silently dropped: `test_the_hand_off_is_reachable_by_keyboard` failed 2 of 3 runs.
   - The guard now ignores only a second **write** while one is in flight.
   - The keyboard hand-off passed 3 of 3, a double click still sends one request, and the staff, hand-off and edge browser tests all pass (23). **#27 needs the same change.**
3. **`negative-check-compliance`: one planted-defect matcher was stale after the #23 merge.** A's footer layout wraps the legal footer in a `div`, so the matcher now follows that line.

## Round 2 results (head `55075c2`; most runs at `24ff129`)
- **Where each run happened:** the full suite and every verify target ran on `24ff129` (answers + #48 + the #27 patch file).
- **What changed after it (`55075c2`):** only the M0 denylist line, the a11y audit's demo states, and the closed pilot page's contact line moved inside its notice.
- **Re-run on `55075c2`:**
  - `verify-m0`;
  - `audit-a11y`;
  - the keyboard walk;
  - `test_public_site.py` and `test_public_legal.py` (78 passed).

### Full suite: 1,585 passed, 6 xfailed, 1 failed, 6 errors (16 min 22 s, nothing excluded)
The only tests not passing are `tests/test_scanner_clamav.py`: **1 failed, 6 errors**.
- The cause is the **environment**: there are no ClamAV signatures, because the egress policy blocks `database.clamav.net`.
- `main` fails the same way here.

Round 1's local-storage failure now passes.

### Verify scripts
| Target | Result | Detail |
|---|---|---|
| `verify-m0` | **PASS** on `55075c2` | 662 offline tests, 0 failed. On `24ff129` it **failed**: 15 tests from #48's `test_sample_demo_browser.py` need Chromium. They are now outside the offline baseline (fixes table) and run under `verify-m10`. |
| `verify-m1` | **PASS** | |
| `verify-m2` | **PASS** | Lifecycle passed; **66/66** |
| `verify-m3a` | **FAIL: environment only** | Intake 292 and upload faults 17 passed. `test-scanner` fails (no ClamAV signatures), and so does the lifecycle. Negative check **53/53**. |
| `verify-m3b` | **FAIL: environment only** | 57 + 21 + 4 + 6 passed. The lifecycle aborts: no ClamAV signatures. Negative check **48/48**. |
| `verify-m4` | **FAIL: environment only** | 227 + 26 passed. The lifecycle aborts: no ClamAV signatures. Negative check **57/57**. |
| `verify-m5` | **PASS** | 149 + 9; lifecycle 45 steps; **39/39** |
| `verify-m6` | **PASS** | 23 + 8; lifecycle 38 steps; **24/24** |
| `verify-m7` | **PASS** | 7 + 13; lifecycle 37 steps; **26/26** |
| `verify-m8` | **PASS** | 68 + 8; lifecycle 33 steps; **26/26** |
| `verify-m9` | **PASS** | 40 + 15; lifecycle 40 steps; **28/28** |
| `verify-m10` | **PASS** | 157 + 7 + 42 (the public UI and #48's browser tests); lifecycle 29 steps; **67/67** planted defects |
| `verify-compliance` | **PASS** | 78 + 3; **29/29** planted defects, including the 4 new ones |

### Browser checks
- **`audit-a11y` (on `55075c2`)**, at 320, 390 and 1280 px, covering every public page, every pilot-form state including the launch's closed state, the legal pages with their banner, the maintenance page and the four demo screens on the sample cases:
  - **0 axe violations** everywhere;
  - **0 focus problems**;
  - **no sideways scrolling**.
  - Still open: `demo-queue` has 1 small target failing at 390 px (open item 7). The demo screens and the pilot form list 1–2 axe items "to review", as in round 1.
  - On `24ff129` the audit crashed before the fix (StopIteration on the old dataset's lane).
- **Keyboard walk** (`scripts/ux_check.py`, 1280 and 390 px, 9 states including the queue's 68 stops): **0** serious or critical axe issues, **0** stops without a visible focus ring, and **0** stops hidden when focused.
- **Launch rehearsal:** the app started with `render.yaml`'s exact settings (form off, no database, proxy trusted), using a scratch script (`launch_check.py`, not committed).
  - **Responses:** one visitor's tour got its pages and the demo's recordings, except the rate-limit 429s and the preview 404 (open items 4 and 6).
  - **Upload:** the button answered exactly "To try it with your own files, contact us."
  - **Device and network:** nothing in local storage until the switch was used, no cookie, and no request to another origin.
  - **Keyboard, at 320, 390 and 1280 px:** these were reached with Tab and showed a focus ring:
    - the skip link (first stop);
    - the WIP banner's `hello@docsdue.uk` link;
    - the closed pilot page's contact link;
    - the demo's **Upload documents** button (Enter shows the refusal) and **Reset demo** button.
- **Screenshots:** 45 full-page screenshots (15 states × 320/390/1280), inspected by eye. No sideways scrolling at any width. The WIP banner shows on exactly the five legal pages.
  - **Found by eye:** the closed pilot page's contact line touching its box (fixed in `55075c2`), and the evidence-comparison label overlap on phones (open item 5).
  - **Looked wrong but was not:** the hero frame in the first full-page capture was blank. That was capture timing; the image loads (2560 px wide) and shows in a viewport capture.

## ⚑ Open items found in round 2 (not fixed here)
1. **The contact mailbox may not exist yet.**
   - `hello@docsdue.uk` is on every page, but `docs/DEPLOY_DEMO.md` and `M10_PLAN.md` still record `docsdue.uk` as **not bought**.
   - Until the domain and a mailbox exist, mail to the only public contact bounces. This is item 1 of the checklist below.
   - Once a provider is chosen, put its name in `business.EMAIL_PROVIDER`, and the privacy notice names it.
2. **Questions for the solicitor review** (the pages are drafts and say so):
   - **Retention:** the privacy notice now states no retention period. UK GDPR Art 13(2)(a) asks for a period or the criteria for one, so the honest wording leaves that open until a period is chosen and enforced.
   - **Consent banner:** is a consent banner needed for the shortcut switch in local storage? The page states the facts and makes no legal argument.
   - **Who handles requests:** the cookies and privacy pages still say pilot requests are stored by Supabase in London. That stays true only if the form is switched on later. With the form off, nothing is collected.
3. **The accessibility statement understates the fixes.**
   - It still lists "single-key shortcuts cannot be switched off" (#35 added the switch) and "the maintenance page shows without its styles" (fixed in round 1).
   - Those are known problems that are now fixed, not overclaims. Removing them needs a re-test date and the audit doc updated together (`legal.A11Y_KNOWN`, `docs/compliance/ACCESSIBILITY_AUDIT.md`), so it is left to its owner.
4. **Per-visitor rate limit at the launch settings: 120 a minute, burst 60, per IP address.**
   - A scripted visitor touring 13 screens in a few seconds made 72 requests. After about 60, pages, fonts and the stylesheet got 429 and rendered unstyled.
   - A person reading at a normal pace stays well under the limit, but several staff behind one office IP address might not.
   - Keeping it, or raising it in `Settings`, is the founder's call. It was not changed.
5. **Phone layout, the demo's evidence comparison (pre-existing since #16, made visible by #48's longer dates).**
   - At 320 and 390 px, the "Requested" and "Statement period" labels run into their values, because the grid's label column can shrink to zero.
   - Proposed one-line fix, checked in Chromium at 320, 390 and 1280 px (labels end before values start, nothing else moves): in `src/api/static/review/app.css`, `.compare { grid-template-columns: max-content minmax(0, 1fr); … }`. The file belongs to the review-screen owners, so it was not applied.
6. **#48's sample cases ask for a preview that is not in the recording.**
   - DD-06 and DD-28 make one 404 request each, for `/v1/…/previews/1`.
   - The screen handles it ("No picture preview for this file"); only the browser console shows the 404. For #48's author.
7. **Still open from round 1:** `demo-queue` has 1 small target failing at 390 px (A's stack).

## Go-live checklist: the single final step (NOT executed)
Everything below waits for **one exact confirmation** from the founder, relayed by the orchestrator. Nothing here has been done: no merge into `main`, no deploy, no DNS change, no account and no purchase.

**Before the step (all must be true):**
- [ ] **Mail works:** `docsdue.uk` is bought, and `hello@docsdue.uk` receives mail (send one test message). Set `business.EMAIL_PROVIDER` to the mailbox's provider.
- [ ] **The founder has picked the merge route:** the PRs in this branch's order through their own reviews, or this integration branch as one merge. #27 takes `patches/pr27-write-guard.patch` first. #48's branch takes the M0 line (above).
- [ ] **Optional:** the open items above are each fixed or accepted (5 is one line; 3 is the statement owner's).
- [ ] **Render:** the account exists, and the Frankfurt region is confirmed in its dashboard (the privacy and cookie pages name it).

**The step itself (in this order):**
1. Merge into `main` by the chosen route. CI and the checks in this report must be green on `main`'s merge commit.
2. **Render:**
   - create the Blueprint from `render.yaml` (one free web service, `docsdue-demo`, Frankfurt, `autoDeploy` off);
   - keep `DOCSDUE_PILOT_FORM=off` and `MDA_MAINTENANCE=0`;
   - leave `DATABASE_URL` unset (with the form off, no database is needed, and `/readyz` reports `not_configured`);
   - then **Manual Deploy**.
3. **Check it** (`docs/DEPLOY_DEMO.md` section 3):
   - `python scripts/warmup.py https://<service>.onrender.com`;
   - the response headers include CSP, HSTS, nosniff, `DENY` and `no-referrer`, and there is no `set-cookie`;
   - `/demo` shows "Interactive demo using sample data. Changes reset. No real documents or emails.";
   - `/pilot` is closed and shows `hello@docsdue.uk`;
   - each legal page shows the work-in-progress banner;
   - a POST to `/v1/tenants/x/drafts` answers 403.
4. **DNS:** add `docsdue.uk` as a custom domain on the Render service, and create the record Render asks for at the domain's registrar. Wait for Render's certificate, then repeat the checks on `https://docsdue.uk`.

**Undo:** set `MDA_MAINTENANCE=1` and restart, or suspend the service. DNS can point back, or be removed.

## Not done here
- No merge into `main`, no deployment, no real host, no DNS, no publishing, no purchase.
- ClamAV signatures cannot be downloaded in this environment: the egress policy blocks `database.clamav.net`, and it was re-checked today.
- Safari, Firefox and real screen readers.
