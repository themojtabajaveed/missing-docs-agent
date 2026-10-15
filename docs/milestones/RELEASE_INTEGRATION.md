# Release integration preview (`docsdue/release-integration`)

**Integration preview. Not for merge.**
- Nothing here goes into `main`.
- Nothing is deployed, and there is no DNS, publishing, payment, credit or secret.
- No existing PR branch was pushed to or changed.

Built by Session C on 15 Oct 2026, from the release merge list the user approved in principle (relayed by the orchestrator at 5:01 PM IST). It shows what the folded release looks like and whether it passes. Each PR still merges through its own review.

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

## ⚑ Flagged for the founder (not resolved here)
- **Retention.** Nothing deletes pilot requests on a schedule; `python -m public.pilot purge` is a command someone has to run.
  - The privacy notice and the pilot form say "up to 12 months … then it is deleted". That holds only while someone runs the command on time.
  - No schedule was added, and **no public wording was changed**.
  - The founder decides between a reliable deletion schedule and wording that matches what happens. The final user-visible wording needs approval either way.
  - A flag sits next to the retention line in `docs/DEPLOY_DEMO.md`.
- **"together with our emails about it"** (#23, `src/public/legal.py`). The database purge cannot delete emails in the operator's mailbox. That promise depends on a manual step, so the flag covers it too.

## Results

RESULTS_TABLE

## Not done here
- No deployment, no real host, no DNS, no publishing.
- ClamAV signatures cannot be downloaded in this environment: the egress policy blocks `database.clamav.net`, and it was re-checked today.
- Safari, Firefox and real screen readers.
