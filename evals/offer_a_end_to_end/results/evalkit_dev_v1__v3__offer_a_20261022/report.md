# Evaluation report: dev_v1 / gemini:gemini-3.5-flash-lite

> **LIVE PROVIDER RUN on synthetic documents.**

- Run `dev_v1__v3__gemini-gemini-3.5-flash-lite__offer_a_20261022` at 2026-10-22T15:49:35+00:00; code commit `d4d6542cab`
- Dataset `dev_v1` (dev), manifest v2, content sha256 `d536dfea97925c08`, **126 documents**, synthetic only, client `Marlowe Dev Trading (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: generator_by_construction: labels are the values the generator wrote into each file. Not independently reviewed; see docs/EVAL_LABELLING.md
- Provider `gemini`, model IDs `gemini-3.5-flash-lite`; prompt v3 (system prompt sha256 `521f4938f1572046`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Accounting (every document is in exactly one bucket)

- Manifest total **126** = processed **98** + failed **18** + unsupported **10**. Reconciled: **YES** (processed 98 + failed 18 + unsupported 10 = 126 vs manifest total 126)
- Expected extractable: 116; processing coverage (processed / expected extractable): **84.5%** (98/116) (95% CI 77-90%)
- Expected unsupported: 10; refused for the expected reason: **10**; not refused or wrong reason: **0**
- Failure and refusal reasons: `{'failed': {'http_error': 18}, 'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`

## Field accuracy

End-to-end divides by all expected-extractable documents (a failure counts as wrong). Conditional divides by processed documents only.

| field | correct | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|
| doc_type | 98 | 84.5% (95% CI 77-90%) | 100.0% | 98 | 0 | 0 | 0 | 0 | 18 |
| date | 98 | 84.5% (95% CI 77-90%) | 100.0% | 88 | 0 | 0 | 0 | 10 | 18 |
| total | 98 | 84.5% (95% CI 77-90%) | 100.0% | 88 | 0 | 0 | 0 | 10 | 18 |
| counterparty | 94 | 81.0% (95% CI 73-87%) | 95.9% | 90 | 4 | 0 | 0 | 4 | 18 |
| counterparty_as_printed | 98 | 84.5% (95% CI 77-90%) | 100.0% | 94 | 0 | 0 | 0 | 4 | 18 |

**All four fields correct:** 94/116 end-to-end = **81.0%** (95% CI 73-87%); conditional on processed = 95.9%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|
| none | 80 | 0 | 0 | 0 | 18 |
| wrong_year | 0 | 6 | 0 | 0 | 0 |
| wrong_client | 0 | 0 | 6 | 0 | 0 |
| not_a_business_doc | 0 | 0 | 0 | 6 | 0 |

| class | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|
| none | 80 | 80 | 98 | 100.0% | 81.6% | 100.0% |
| wrong_year | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_client | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |

- Real problem called fine (safety-relevant): **0/18** = 0.0% of processed problem documents
- False alarm (fine document flagged): 0/80 = 0.0%

## Review load and silent errors

- Auto-accepted: **11**; sent to a person: **115**; review rate **91.3%**
- Silent errors (auto-accepted but wrong): **0** = 0.0% of auto-accepted, 0.0% of all documents
- Definition: auto-accepted (v3) = every reported value verified against the document's own text (state 'extracted'), doc_type not 'other', issue check says none; confidence is not used. everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- Latency over 116 provider calls: p50 24703.2 ms, p95 62567.6 ms, max 62710.3 ms
- Tokens over 98/116 calls that reported usage: 83856 in, 31153 out
- Cost: not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|
| ambiguous_date | 6 | 6 | 0 | 0 | 6 | 100.0% |
| british_text | 8 | 7 | 1 | 0 | 7 | 87.5% |
| clean | 14 | 13 | 1 | 0 | 13 | 92.9% |
| junk | 6 | 6 | 0 | 0 | 6 | 100.0% |
| null_date | 4 | 4 | 0 | 0 | 4 | 100.0% |
| null_total | 4 | 4 | 0 | 0 | 4 | 100.0% |
| numeric_date | 8 | 4 | 4 | 0 | 4 | 50.0% |
| ocr_noise | 10 | 5 | 5 | 0 | 1 | 10.0% |
| pdf_multipage | 6 | 5 | 1 | 0 | 5 | 83.3% |
| pdf_scanned | 8 | 8 | 0 | 0 | 8 | 100.0% |
| pdf_text | 10 | 6 | 4 | 0 | 6 | 60.0% |
| photo_jpeg | 10 | 8 | 2 | 0 | 8 | 80.0% |
| photo_png | 10 | 10 | 0 | 0 | 10 | 100.0% |
| unsupported | 10 | 0 | 0 | 10 | 0 | n/a |
| wrong_client | 6 | 6 | 0 | 0 | 6 | 100.0% |
| wrong_year | 6 | 6 | 0 | 0 | 6 | 100.0% |

## Failures and refusals (28)

- `dev-005` [clean] failed: http_error
- `dev-020` [british_text] failed: http_error
- `dev-023` [numeric_date] failed: http_error
- `dev-025` [numeric_date] failed: http_error
- `dev-028` [numeric_date] failed: http_error
- `dev-030` [numeric_date] failed: http_error
- `dev-031` [ocr_noise] failed: http_error
- `dev-035` [ocr_noise] failed: http_error
- `dev-036` [ocr_noise] failed: http_error
- `dev-039` [ocr_noise] failed: http_error
- `dev-040` [ocr_noise] failed: http_error
- `dev-041` [pdf_text] failed: http_error
- `dev-044` [pdf_text] failed: http_error
- `dev-045` [pdf_text] failed: http_error
- `dev-049` [pdf_text] failed: http_error
- `dev-053` [pdf_multipage] failed: http_error
- `dev-080` [photo_jpeg] failed: http_error
- `dev-083` [photo_jpeg] failed: http_error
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

## Field errors (4; first 40, all are in report.json)

- `dev-032` [ocr_noise] counterparty: wrong_value, truth 'Linwood Print (SYN)', predicted 'Linwood Print (5YN)'
- `dev-033` [ocr_noise] counterparty: wrong_value, truth 'Wexley Packaging (SYN)', predicted 'Wex1ey Packaging (5YN)'
- `dev-034` [ocr_noise] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Brook & Ha1e (SYN)'
- `dev-038` [ocr_noise] counterparty: wrong_value, truth 'Ambrose Trade Supplies (SYN)', predicted 'Ambrose Trade Supp1ies (SYN)'

## Issue errors (0)

- none

## Limits of this report

- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
