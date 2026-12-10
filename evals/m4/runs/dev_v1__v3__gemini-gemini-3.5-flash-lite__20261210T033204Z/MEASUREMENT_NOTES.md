# v4.3 measurement on dev_v1, 10 Dec 2026

One live run, made once after the v4.3 change, at commit `53a0ee5` (clean tree). Prompt v4.3 (system sha256 `1c00bad3f2ac…`), schema 4,
`gemini:gemini-3.5-flash-lite`, 7 s between calls. Manifest dev_v1 v3 (content `7ab7831761d04d98`): the same labels as the v4.1 and v4.2 runs, now
with the owner's approval of the 42 rewritten sales invoices recorded (10 Dec 2026). Rescores IDENTICAL.

v4.3 changes one sentence against v4.2. v4.2 told the model to fill counterparty "even when the same name is also the issuer", with no scope, and on
sales-invoice pictures and scans the model applied it there too. The sentence is now scoped: on a purchase invoice or a receipt the supplier is both
issuer and counterparty (the v4.2 rule, kept); on a sales invoice the counterparty is the customer it is billed to, never the issuer. No check, guard,
threshold, label or scoring rule changed.

All four fields means doc_type, date, total and counterparty all correct, end to end over the 116 extractable documents.

| Measure | October v3 run, OLD fixtures, manifest `d536dfea` (not compared) | v4.1 (`…20261209T211520Z`, `c41b0f64`) | v4.2 (`…20261209T222426Z`, `c41b0f64`) | v4.3 (this run, `7ab78317`) |
|---|---|---|---|---|
| Processed / failed / unsupported | 116 / 0 / 10 | 114 / 2 / 10 | 116 / 0 / 10 | 115 / 1 / 10 |
| Provider errors | 0 | 2 (HTTP 503) | 0 | **1** (HTTP 503 on dev-111, after its one retry) |
| Document errors | 0 | 0 | 0 | 0 |
| doc_type | 116/116 | 114/116 | 116/116 | 115/116 (the provider failure) |
| **All four fields** | **108/116 = 93.1%** | **80/116 = 69.0%** | **96/116 = 82.8%** | **106/116 = 91.4%** |
| counterparty | 108/116 | 80/116 | 96/116 | 106/116 |
| date / total | 116 / 116 | 114 / 114 | 116 / 116 | 115 / 115 |
| issuer (extra field) | n/a | 103/110 | 105/110 | 105/110 |
| **Silent errors** | 0 | 2 | 0 | **0** |
| Real problem called fine | 0/18 | 0/18 | 0/18 | 0/18 |
| False alarms | 0/98 | 0/96 | 0/98 | 0/98 |
| Review rate | 90.5% | 90.5% | 90.5% | 90.5% |

**106/116 on manifest `7ab78317`. The October 108/116 was on manifest `d536dfea`, on the old fixtures, and is not compared.** Per the instruction, no v4.4 was started.

## FROZEN.json moved after this run

This run was made on dev_v1 `7ab78317…` (`run.json`). **After the run, FROZEN.json moved: dev_v1 from `7ab78317…` to `e9beb665…`, and regression_v1
from `53a1c204…` to `35d3e937…`** (heldout_v1 unchanged). The move is the owner's approval record, which sits in the review record of each of the 61
rewritten sales invoices (42 of them in dev_v1): its `decided_by` was rewritten from his written name to a reference, "the owner (the operator named in
src/public/business.py)", because his name is kept out of project data files. The approval record itself was added before this run (`c41b0f64…` to
`7ab78317…`). No label, file or path changed: the two dev_v1 manifests differ only in the review records of those 42 documents.

**Rescoring this run's raw replies against the new manifest `e9beb665…` gives metrics identical to this run's stored report** (106/116 on all four
fields). `evalkit rescore` also says IDENTICAL; it scores against the manifest the run was made on, archived byte for byte as
`data/eval/manifests/history/dev_v1@7ab7831761d04d98.json`. That archive is the exact bytes this run was measured on, so it keeps his written name and
cannot be edited without falsifying that record; it is why `tests/test_public_legal.py` fails on this branch.

## The 10 errors left

- **The stated cause is gone.** The issuer given as the counterparty: 10 in v4.2 (dev-057, 065, 068, 071, 074, 075, 078, 081, 084, dev-108), **0** here.
  Every one of the ten now reads the customer billed.
- **Purchases did not regress.** No purchase document has an empty counterparty. The 5 purchase errors are the same 5 as in v4.2, OCR-damaged
  names copied as printed: dev-032 `Linwood Print (5YN)`, dev-033 `Wex1ey Packaging (5YN)`, dev-036 `Ha1den Tools (SYN)`, dev-038
  `Ambrose Trade Supp1ies (SYN)`, dev-039 `Corvin 5tationery (SYN)`.
- **Sales OCR copies: 3**, the same as in v4.2 (dev-031, 034, 040).
- **Junk: 2.** dev-111 is the provider error: no reading, so it counts against every field. dev-113 (cinema tickets): counterparty null this
  time, `Odeon Riverside (SYN)` in v4.2; wrong both times against the label `Odeon Riverside`.

The arithmetic behind the ceiling: with the 8 OCR copies and the 2 junk errors left as they were in v4.2, the ceiling on these labels was 106/116 even with all ten
sales errors fixed. Going higher would need the OCR copies, which the instruction leaves as they are, or the junk documents, to change.

## What this measurement does not prove

- That v4.3 is better than v4.2 in general: one run, one model, synthetic data, 116 items. The 10 recovered documents are one observation, not a rate.
- That v4.3 is better than main's prompt v3 in general. The like-for-like row was measured after this note: prompt v3 on these same files and label values scores 68/116 (run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T082813Z`, files on branch `claude/compassionate-bohr-l8ziz5` at commit `13c7ca2`), against 106/116 here; 42 of its 48 counterparty misses are rewritten sales invoices where v3, having no issuer field, gives the issuer as the counterparty. The target moved; v3 did not regress.
- A like-for-like comparison with the 108/116 baseline. That baseline ran prompt v3 on the OLD fixtures, and 42 of these documents are different files
  now. The like-for-like row is prompt v3 on THESE fixtures (the baseline-on-new-fixtures run, recorded separately and never mixed with this one).
- What dev-111 would have read: the provider failed twice (HTTP 503) and nothing was retried beyond the one built-in retry.
- Anything about heldout_v1, which was neither touched nor run.
- That any config may run. The labels are approved; the prompt is not. No config is approved for v4.3.
- Provider tier: **undetermined.** The key is injected by the proxy and its project is not visible from the session. This note assumes the free tier
  and claims nothing else.

## Correction, 10 Dec 2026

The October column was headed as a baseline and set against this run's figures. It was scored on the old fixtures (manifest v1 `7a159017`, rescored on v2 `d536dfea`), where 42 of the 126 files are different documents, so it is not compared with this run. Each figure in the table now names its manifest. `c41b0f64`, `7ab78317` and `e9beb665` carry identical labels and files; only review records differ. The like-for-like baseline is prompt v3 on the rewritten files: 68/116 (`evals/m4/measurements.json`). No figure changed.
