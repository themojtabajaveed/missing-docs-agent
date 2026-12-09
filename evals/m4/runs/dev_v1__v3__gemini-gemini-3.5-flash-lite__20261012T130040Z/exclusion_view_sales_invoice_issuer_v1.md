# Evaluation report: dev_v1 / gemini:gemini-3.5-flash-lite

> **LIVE PROVIDER RUN on synthetic documents.**

> **Addendum.** Written 2026-12-09 from this run's raw.jsonl and the manifest it was made on (content sha256 7a159017f7ddee2c). The run's own report.json and report.md are unchanged; this file only adds the view with the documented exclusion removed.

> **Every score is printed twice: raw on all 126 documents, and with 42 documented exclusions removed. See Exclusion below.**

- Run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z` at 2026-10-12T13:00:41+00:00; code commit `1d9f758dc0`
- Dataset `dev_v1` (dev), manifest v1, content sha256 `7a159017f7ddee2c`, **126 documents**, synthetic only, client `Marlowe Dev Trading (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: generator_by_construction: labels are the values the generator wrote into each file. Not independently reviewed; see docs/EVAL_LABELLING.md
- Provider `gemini`, model IDs `gemini-3.5-flash-lite`; prompt v3 (system prompt sha256 `521f4938f1572046`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Exclusion (applied at scoring and reporting time only)

- **42 of 126 documents are excluded from the second view** of every score below. The first view is the raw score on all documents.
- They are NOT removed from the set: scoring and reporting only; documents, labels and manifests unchanged. They were sent to the provider like every other document, and they count in the raw view.
- Excluded by category: `{'ambiguous_date': 2, 'british_text': 3, 'clean': 5, 'null_date': 2, 'null_total': 2, 'numeric_date': 3, 'ocr_noise': 4, 'pdf_multipage': 2, 'pdf_scanned': 3, 'pdf_text': 4, 'photo_jpeg': 4, 'photo_png': 4, 'wrong_client': 2, 'wrong_year': 2}`
- List `sales_invoice_issuer_v1` (`data/eval/exclusions/sales_invoice_issuer_v1.json`), decided 2026-12-09 by the owner (decision C), relayed to the build session; 42 documents here.
  - Why: All 61 documents labelled sales_invoice in dev_v1 (42) and regression_v1 (19) print a Customer and a different Billed-to business and name no issuer. The doc_type label (the client's own sale) follows the Customer line and the addressed_to label (the client) follows the Billed-to line; the two lines contradict, so the labels cannot both be what the document says. Their doc_type, counterparty and issue scores measure the fixture defect, not the model.
  - Evidence: `data/eval/exclusions/sales_invoice_issuer_v1_evidence.md`
  - Retired when: Decision A (v4.1) rewrites the sales-invoice fixtures so the client issues and the customer is billed. The rewritten files have new sha256, so this list stops matching and scoring refuses until it is retired in the same reviewed change.
  - Not covered: heldout_v1 was not examined (it is never opened outside a --final run); this list does not cover it.
- Excluded ids (one-line reason for each in the list file): `dev-001`, `dev-004`, `dev-007`, `dev-010`, `dev-013`, `dev-015`, `dev-018`, `dev-021`, `dev-023`, `dev-026`, `dev-029`, `dev-031`, `dev-034`, `dev-037`, `dev-040`, `dev-041`, `dev-044`, `dev-047`, `dev-050`, `dev-051`, `dev-054`, `dev-057`, `dev-060`, `dev-063`, `dev-065`, `dev-068`, `dev-071`, `dev-074`, `dev-075`, `dev-078`, `dev-081`, `dev-084`, `dev-085`, `dev-088`, `dev-091`, `dev-094`, `dev-095`, `dev-098`, `dev-099`, `dev-102`, `dev-105`, `dev-108`

## Accounting (every document is in exactly one bucket)

- **all 126 documents (raw)**: manifest total **126** = processed **116** + failed **0** + unsupported **10**. Reconciled: **YES** (processed 116 + failed 0 + unsupported 10 = 126 vs manifest total 126)
  - Expected extractable 116; processing coverage **100.0%** (116/116) (95% CI 97-100%)
  - Expected unsupported 10; refused for the expected reason **10**; not refused or wrong reason **0**
  - Failure and refusal reasons: `{'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`
- **excluding 42 (84 left)**: manifest total **84** = processed **74** + failed **0** + unsupported **10**. Reconciled: **YES** (processed 74 + failed 0 + unsupported 10 = 84 vs manifest total 84)
  - Expected extractable 74; processing coverage **100.0%** (74/74) (95% CI 95-100%)
  - Expected unsupported 10; refused for the expected reason **10**; not refused or wrong reason **0**
  - Failure and refusal reasons: `{'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`

## Field accuracy

End-to-end divides by all expected-extractable documents in the view (a failure counts as wrong). Conditional divides by processed documents only.

| field | view | correct | of | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|---|---|
| doc_type | all 126 documents (raw) | 116 | 116 | 100.0% (95% CI 97-100%) | 100.0% | 116 | 0 | 0 | 0 | 0 | 0 |
| doc_type | excluding 42 (84 left) | 74 | 74 | 100.0% (95% CI 95-100%) | 100.0% | 74 | 0 | 0 | 0 | 0 | 0 |
| date | all 126 documents (raw) | 116 | 116 | 100.0% (95% CI 97-100%) | 100.0% | 106 | 0 | 0 | 0 | 10 | 0 |
| date | excluding 42 (84 left) | 74 | 74 | 100.0% (95% CI 95-100%) | 100.0% | 66 | 0 | 0 | 0 | 8 | 0 |
| total | all 126 documents (raw) | 116 | 116 | 100.0% (95% CI 97-100%) | 100.0% | 106 | 0 | 0 | 0 | 10 | 0 |
| total | excluding 42 (84 left) | 74 | 74 | 100.0% (95% CI 95-100%) | 100.0% | 66 | 0 | 0 | 0 | 8 | 0 |
| counterparty | all 126 documents (raw) | 106 | 116 | 91.4% (95% CI 85-95%) | 91.4% | 102 | 8 | 2 | 0 | 4 | 0 |
| counterparty | excluding 42 (84 left) | 67 | 74 | 90.5% (95% CI 82-95%) | 90.5% | 63 | 5 | 2 | 0 | 4 | 0 |
| counterparty_as_printed | all 126 documents (raw) | 114 | 116 | 98.3% (95% CI 94-100%) | 98.3% | 110 | 0 | 2 | 0 | 4 | 0 |
| counterparty_as_printed | excluding 42 (84 left) | 72 | 74 | 97.3% (95% CI 91-99%) | 97.3% | 68 | 0 | 2 | 0 | 4 | 0 |

- **All four fields correct, all 126 documents (raw):** 106/116 end-to-end = **91.4%** (95% CI 85-95%); conditional on processed = 91.4%.
- **All four fields correct, excluding 42 (84 left):** 67/74 end-to-end = **90.5%** (95% CI 82-95%); conditional on processed = 90.5%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| view | true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|---|
| all 126 documents (raw) | none | 98 | 0 | 0 | 0 | 0 |
| all 126 documents (raw) | wrong_year | 0 | 6 | 0 | 0 | 0 |
| all 126 documents (raw) | wrong_client | 0 | 0 | 6 | 0 | 0 |
| all 126 documents (raw) | not_a_business_doc | 0 | 0 | 0 | 6 | 0 |
| excluding 42 (84 left) | none | 60 | 0 | 0 | 0 | 0 |
| excluding 42 (84 left) | wrong_year | 0 | 4 | 0 | 0 | 0 |
| excluding 42 (84 left) | wrong_client | 0 | 0 | 4 | 0 | 0 |
| excluding 42 (84 left) | not_a_business_doc | 0 | 0 | 0 | 6 | 0 |

| class | view | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|---|
| none | all 126 documents (raw) | 98 | 98 | 98 | 100.0% | 100.0% | 100.0% |
| none | excluding 42 (84 left) | 60 | 60 | 60 | 100.0% | 100.0% | 100.0% |
| wrong_year | all 126 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_year | excluding 42 (84 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| wrong_client | all 126 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_client | excluding 42 (84 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | all 126 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | excluding 42 (84 left) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |

- **all 126 documents (raw)**: real problem called fine (safety-relevant) **0/18** = 0.0% of processed problem documents; false alarm (fine document flagged) 0/98 = 0.0%
- **excluding 42 (84 left)**: real problem called fine (safety-relevant) **0/14** = 0.0% of processed problem documents; false alarm (fine document flagged) 0/60 = 0.0%

## Review load and silent errors

- **all 126 documents (raw)**: auto-accepted **12**; sent to a person **114**; review rate **90.5%**; silent errors (auto-accepted but wrong) **0** = 0.0% of auto-accepted, 0.0% of all documents
- **excluding 42 (84 left)**: auto-accepted **7**; sent to a person **77**; review rate **91.7%**; silent errors (auto-accepted but wrong) **0** = 0.0% of auto-accepted, 0.0% of all documents
- Definition: auto-accepted (v3) = every reported value verified against the document's own text (state 'extracted'), doc_type not 'other', issue check says none; confidence is not used. everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- **all 126 documents (raw)**: latency over 116 provider calls p50 1709.2 ms, p95 3123.1 ms, max 24412.4 ms; tokens over 116/116 calls that reported usage 96783 in, 37131 out; cost not computed. no prices supplied: cost not computed (nothing is invented)
- **excluding 42 (84 left)**: latency over 74 provider calls p50 1696.9 ms, p95 5043.0 ms, max 24412.4 ms; tokens over 74/74 calls that reported usage 60918 in, 23372 out; cost not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | view | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|---|
| ambiguous_date | all 126 documents (raw) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| ambiguous_date | excluding 42 (84 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| british_text | all 126 documents (raw) | 8 | 8 | 0 | 0 | 8 | 100.0% |
| british_text | excluding 42 (84 left) | 5 | 5 | 0 | 0 | 5 | 100.0% |
| clean | all 126 documents (raw) | 14 | 14 | 0 | 0 | 14 | 100.0% |
| clean | excluding 42 (84 left) | 9 | 9 | 0 | 0 | 9 | 100.0% |
| junk | all 126 documents (raw) | 6 | 6 | 0 | 0 | 4 | 66.7% |
| junk | excluding 42 (84 left) | 6 | 6 | 0 | 0 | 4 | 66.7% |
| null_date | all 126 documents (raw) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| null_date | excluding 42 (84 left) | 2 | 2 | 0 | 0 | 2 | 100.0% |
| null_total | all 126 documents (raw) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| null_total | excluding 42 (84 left) | 2 | 2 | 0 | 0 | 2 | 100.0% |
| numeric_date | all 126 documents (raw) | 8 | 8 | 0 | 0 | 8 | 100.0% |
| numeric_date | excluding 42 (84 left) | 5 | 5 | 0 | 0 | 5 | 100.0% |
| ocr_noise | all 126 documents (raw) | 10 | 10 | 0 | 0 | 2 | 20.0% |
| ocr_noise | excluding 42 (84 left) | 6 | 6 | 0 | 0 | 1 | 16.7% |
| pdf_multipage | all 126 documents (raw) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| pdf_multipage | excluding 42 (84 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| pdf_scanned | all 126 documents (raw) | 8 | 8 | 0 | 0 | 8 | 100.0% |
| pdf_scanned | excluding 42 (84 left) | 5 | 5 | 0 | 0 | 5 | 100.0% |
| pdf_text | all 126 documents (raw) | 10 | 10 | 0 | 0 | 10 | 100.0% |
| pdf_text | excluding 42 (84 left) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| photo_jpeg | all 126 documents (raw) | 10 | 10 | 0 | 0 | 10 | 100.0% |
| photo_jpeg | excluding 42 (84 left) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| photo_png | all 126 documents (raw) | 10 | 10 | 0 | 0 | 10 | 100.0% |
| photo_png | excluding 42 (84 left) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| unsupported | all 126 documents (raw) | 10 | 0 | 0 | 10 | 0 | n/a |
| unsupported | excluding 42 (84 left) | 10 | 0 | 0 | 10 | 0 | n/a |
| wrong_client | all 126 documents (raw) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| wrong_client | excluding 42 (84 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| wrong_year | all 126 documents (raw) | 6 | 6 | 0 | 0 | 6 | 100.0% |
| wrong_year | excluding 42 (84 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |

## Failures and refusals (10 raw) Ids marked **[excluded]** count in the raw view only.

- `dev-117` [unsupported] unsupported: corrupt_file - OSError: image file is truncated
- `dev-118` [unsupported] unsupported: unsupported_type - signature b'PK\x03\x04'
- `dev-119` [unsupported] unsupported: encrypted_pdf
- `dev-120` [unsupported] unsupported: corrupt_file - PdfStreamError: Stream has ended unexpectedly
- `dev-121` [unsupported] unsupported: unsupported_type - signature b'GIF8'
- `dev-122` [unsupported] unsupported: too_many_pages - 21 pages > 20
- `dev-123` [unsupported] unsupported: corrupt_file - OSError: image file is truncated (30 bytes not processed)
- `dev-124` [unsupported] unsupported: encrypted_pdf
- `dev-125` [unsupported] unsupported: unsupported_type - signature b'PK\x03\x04'
- `dev-126` [unsupported] unsupported: unsupported_type - signature b'\x7fELF'

## Field errors (10 raw; first 40, all are in report.json) Ids marked **[excluded]** count in the raw view only.

- `dev-031` **[excluded]** [ocr_noise] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Elmstead Care (5YN)'
- `dev-032` [ocr_noise] counterparty: wrong_value, truth 'Linwood Print (SYN)', predicted 'Linwood Print (5YN)'
- `dev-033` [ocr_noise] counterparty: wrong_value, truth 'Wexley Packaging (SYN)', predicted 'Wex1ey Packaging (5YN)'
- `dev-034` **[excluded]** [ocr_noise] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Brook & Ha1e (SYN)'
- `dev-036` [ocr_noise] counterparty: wrong_value, truth 'Halden Tools (SYN)', predicted 'Ha1den Tools (SYN)'
- `dev-038` [ocr_noise] counterparty: wrong_value, truth 'Ambrose Trade Supplies (SYN)', predicted 'Ambrose Trade Supp1ies (SYN)'
- `dev-039` [ocr_noise] counterparty: wrong_value, truth 'Corvin Stationery (SYN)', predicted 'Corvin 5tationery (SYN)'
- `dev-040` **[excluded]** [ocr_noise] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Dunmore Lettings (5YN)'
- `dev-111` [junk] counterparty: hallucinated, truth None, predicted "Luigi's Corner"
- `dev-113` [junk] counterparty: hallucinated, truth None, predicted 'Odeon Riverside'

## Issue errors (0 raw) Ids marked **[excluded]** count in the raw view only.

- none

## Limits of this report

- **Exclusion:** 42 documents are left out of the second view of every score (lists: `sales_invoice_issuer_v1` of 2026-12-09). The first view always includes them. Neither view alone is the whole picture.
- **Product limit (not a fixture issue):** The product has no issuer field, so it cannot distinguish a document the client issued from one addressed to the client. This holds whatever happens to the fixtures, and is the finding carried into v4.1.
- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
