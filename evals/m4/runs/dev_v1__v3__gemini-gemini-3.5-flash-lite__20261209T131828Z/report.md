# Evaluation report: dev_v1 / gemini:gemini-3.5-flash-lite

> **LIVE PROVIDER RUN on synthetic documents.**

- Run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261209T131828Z` at 2026-12-09T13:18:28+00:00; code commit `a116291997`
- Dataset `dev_v1` (dev), manifest v2, content sha256 `d536dfea97925c08`, **126 documents**, synthetic only, client `Marlowe Dev Trading (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: generator_by_construction: labels are the values the generator wrote into each file. Not independently reviewed; see docs/EVAL_LABELLING.md
- Provider `gemini`, model IDs `gemini-3.5-flash-lite`; prompt v4 (system prompt sha256 `873cd79d13d9ae9c`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Accounting (every document is in exactly one bucket)

- Manifest total **126** = processed **112** + failed **4** + unsupported **10**. Reconciled: **YES** (processed 112 + failed 4 + unsupported 10 = 126 vs manifest total 126)
- Expected extractable: 116; processing coverage (processed / expected extractable): **96.5%** (112/116) (95% CI 91-99%)
- Expected unsupported: 10; refused for the expected reason: **10**; not refused or wrong reason: **0**
- Failure and refusal reasons: `{'failed': {'http_error': 4}, 'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`

## Field accuracy

End-to-end divides by all expected-extractable documents (a failure counts as wrong). Conditional divides by processed documents only.

| field | correct | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|
| doc_type | 107 | 92.2% (95% CI 86-96%) | 95.5% | 107 | 5 | 0 | 0 | 0 | 4 |
| date | 112 | 96.5% (95% CI 91-99%) | 100.0% | 102 | 0 | 0 | 0 | 10 | 4 |
| total | 112 | 96.5% (95% CI 91-99%) | 100.0% | 102 | 0 | 0 | 0 | 10 | 4 |
| counterparty | 102 | 87.9% (95% CI 81-93%) | 91.1% | 98 | 10 | 0 | 0 | 4 | 4 |
| counterparty_as_printed | 110 | 94.8% (95% CI 89-98%) | 98.2% | 106 | 2 | 0 | 0 | 4 | 4 |

**All four fields correct:** 98/116 end-to-end = **84.5%** (95% CI 77-90%); conditional on processed = 87.5%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|
| none | 95 | 0 | 0 | 0 | 3 |
| wrong_year | 0 | 5 | 0 | 0 | 1 |
| wrong_client | 0 | 0 | 6 | 0 | 0 |
| not_a_business_doc | 0 | 0 | 0 | 6 | 0 |

| class | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|
| none | 95 | 95 | 98 | 100.0% | 96.9% | 100.0% |
| wrong_year | 5 | 5 | 6 | 100.0% | 83.3% | 100.0% |
| wrong_client | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |

- Real problem called fine (safety-relevant): **0/17** = 0.0% of processed problem documents
- False alarm (fine document flagged): 0/95 = 0.0%

## Review load and silent errors

- Auto-accepted: **11**; sent to a person: **115**; review rate **91.3%**
- Silent errors (auto-accepted but wrong): **1** = 9.1% of auto-accepted, 0.8% of all documents
- Definition: auto-accepted (v3) = every reported value verified against the document's own text (state 'extracted'), doc_type not 'other', issue check says none; confidence is not used. everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- Latency over 116 provider calls: p50 1988.7 ms, p95 10523.1 ms, max 47960.3 ms
- Tokens over 112/116 calls that reported usage: 98879 in, 35820 out
- Cost: not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|
| ambiguous_date | 6 | 6 | 0 | 0 | 6 | 100.0% |
| british_text | 8 | 7 | 1 | 0 | 6 | 75.0% |
| clean | 14 | 13 | 1 | 0 | 13 | 92.9% |
| junk | 6 | 6 | 0 | 0 | 5 | 83.3% |
| null_date | 4 | 4 | 0 | 0 | 3 | 75.0% |
| null_total | 4 | 4 | 0 | 0 | 4 | 100.0% |
| numeric_date | 8 | 8 | 0 | 0 | 8 | 100.0% |
| ocr_noise | 10 | 10 | 0 | 0 | 2 | 20.0% |
| pdf_multipage | 6 | 6 | 0 | 0 | 6 | 100.0% |
| pdf_scanned | 8 | 8 | 0 | 0 | 7 | 87.5% |
| pdf_text | 10 | 10 | 0 | 0 | 10 | 100.0% |
| photo_jpeg | 10 | 9 | 1 | 0 | 9 | 90.0% |
| photo_png | 10 | 10 | 0 | 0 | 10 | 100.0% |
| unsupported | 10 | 0 | 0 | 10 | 0 | n/a |
| wrong_client | 6 | 6 | 0 | 0 | 4 | 66.7% |
| wrong_year | 6 | 5 | 1 | 0 | 5 | 83.3% |

## Failures and refusals (14)

- `dev-001` [clean] failed: http_error
- `dev-016` [british_text] failed: http_error
- `dev-082` [photo_jpeg] failed: http_error
- `dev-100` [wrong_year] failed: http_error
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

## Field errors (15; first 40, all are in report.json)

- `dev-021` [british_text] doc_type: wrong_value, truth 'sales_invoice', predicted 'purchase_invoice'
- `dev-031` [ocr_noise] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Elmstead Care (5YN)'
- `dev-032` [ocr_noise] counterparty: wrong_value, truth 'Linwood Print (SYN)', predicted 'Linwood Print (5YN)'
- `dev-033` [ocr_noise] counterparty: wrong_value, truth 'Wexley Packaging (SYN)', predicted 'Wex1ey Packaging (5YN)'
- `dev-034` [ocr_noise] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Brook & Ha1e (SYN)'
- `dev-036` [ocr_noise] counterparty: wrong_value, truth 'Halden Tools (SYN)', predicted 'Ha1den Tools (SYN)'
- `dev-038` [ocr_noise] counterparty: wrong_value, truth 'Ambrose Trade Supplies (SYN)', predicted 'Ambrose Trade Supp1ies (SYN)'
- `dev-039` [ocr_noise] counterparty: wrong_value, truth 'Corvin Stationery (SYN)', predicted 'Corvin 5tationery (SYN)'
- `dev-040` [ocr_noise] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Dunmore Lettings (5YN)'
- `dev-057` [pdf_scanned] doc_type: wrong_value, truth 'sales_invoice', predicted 'purchase_invoice'
- `dev-091` [null_date] doc_type: wrong_value, truth 'sales_invoice', predicted 'purchase_invoice'
- `dev-105` [wrong_client] doc_type: wrong_value, truth 'sales_invoice', predicted 'purchase_invoice'
- `dev-108` [wrong_client] doc_type: wrong_value, truth 'sales_invoice', predicted 'purchase_invoice'
- `dev-108` [wrong_client] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Ridgeway Plumbing Ltd (SYNTHETIC)'
- `dev-113` [junk] counterparty: wrong_value, truth 'Odeon Riverside', predicted 'Odeon Riverside (SYN)'

## Issue errors (0)

- none

## Limits of this report

- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
