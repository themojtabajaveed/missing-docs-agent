# N: the product's name as one constant

Commit under test: `4d9be95`, on a clean checkout.

| Check | Result |
|---|---|
| `make verify-m10` | **PASS** (125 s). test-public 43, test-public-db 6, test-public-ui 8; lifecycle 29 steps; 32/32 planted defects caught, including the new "a page types a name instead of product.NAME". |
| `tests/test_product_name.py` | No tracked code, template, config, SQL or test file outside `src/product.py` types the display name. Renaming it in-process to "Ledgerline" reaches every page, title, meta description and the demo shell, with the monogram derived from the new name. |
| Screenshots | 27 states (landing, queue, pilot form in all its states, privacy, 404) at 1440, 1024 and 390 px, before (#20) and after. **All 27 are pixel-identical** (`pixel_diff.json`): the refactor changes nothing a visitor sees. |
| `scripts/ux_check.py` (after) | 0 serious or critical axe violations; every Tab stop has a visible focus and is never hidden (`after/ux_check.md`). |

**Caught on the way.** The first clean-checkout run failed: the new test file typed the name in two places, and the local run had missed this because the file was not yet tracked. It was fixed in `4d9be95`.

**Not in this PR.**
- The staff screens (not public) still use the codebase's working title, "Missing-Docs". Switching them to `product.NAME` touches the M6–M9 titles and tests, so it is listed as a follow-up.
- Docs keep the name in prose (UX_PLAN.md, C-15).
