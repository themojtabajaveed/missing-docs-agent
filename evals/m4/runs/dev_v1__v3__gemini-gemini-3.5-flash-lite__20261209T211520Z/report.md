# Evaluation report: dev_v1 / gemini:gemini-3.5-flash-lite

> **LIVE PROVIDER RUN on synthetic documents.**

- Run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261209T211520Z` at 2026-12-09T21:15:23+00:00; code commit `d1df9b5595`
- Dataset `dev_v1` (dev), manifest v3, content sha256 `c41b0f64c7f8e3a3`, **126 documents**, synthetic only, client `Marlowe Dev Trading (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: generator_by_construction: labels are the values the generator wrote into each file. Not independently reviewed; see docs/EVAL_LABELLING.md
- Provider `gemini`, model IDs `gemini-3.5-flash-lite`; prompt v4.1 (system prompt sha256 `5e025e425ca2f292`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Accounting (every document is in exactly one bucket)

- Manifest total **126** = processed **114** + failed **2** + unsupported **10**. Reconciled: **YES** (processed 114 + failed 2 + unsupported 10 = 126 vs manifest total 126)
- Expected extractable: 116; processing coverage (processed / expected extractable): **98.3%** (114/116) (95% CI 94-100%)
- Expected unsupported: 10; refused for the expected reason: **10**; not refused or wrong reason: **0**
- Failure and refusal reasons: `{'failed': {'http_error': 2}, 'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`

## Field accuracy

End-to-end divides by all expected-extractable documents (a failure counts as wrong). Conditional divides by processed documents only.

| field | correct | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|
| doc_type | 114 | 98.3% (95% CI 94-100%) | 100.0% | 114 | 0 | 0 | 0 | 0 | 2 |
| date | 114 | 98.3% (95% CI 94-100%) | 100.0% | 104 | 0 | 0 | 0 | 10 | 2 |
| total | 114 | 98.3% (95% CI 94-100%) | 100.0% | 104 | 0 | 0 | 0 | 10 | 2 |
| counterparty | 80 | 69.0% (95% CI 60-77%) | 70.2% | 76 | 10 | 0 | 24 | 4 | 2 |
| counterparty_as_printed | 86 | 74.1% (95% CI 65-81%) | 75.4% | 82 | 4 | 0 | 24 | 4 | 2 |

**All four fields correct:** 80/116 end-to-end = **69.0%** (95% CI 60-77%); conditional on processed = 70.2%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|
| none | 96 | 0 | 0 | 0 | 2 |
| wrong_year | 0 | 6 | 0 | 0 | 0 |
| wrong_client | 0 | 0 | 6 | 0 | 0 |
| not_a_business_doc | 0 | 0 | 0 | 6 | 0 |

| class | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|
| none | 96 | 96 | 98 | 100.0% | 98.0% | 100.0% |
| wrong_year | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_client | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |

- Real problem called fine (safety-relevant): **0/18** = 0.0% of processed problem documents
- False alarm (fine document flagged): 0/96 = 0.0%

## Review load and silent errors

- Auto-accepted: **12**; sent to a person: **114**; review rate **90.5%**
- Silent errors (auto-accepted but wrong): **2** = 16.7% of auto-accepted, 1.6% of all documents
- Definition: auto-accepted (v3) = every reported value verified against the document's own text (state 'extracted'), doc_type not 'other', issue check says none; confidence is not used. everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- Latency over 116 provider calls: p50 3372.1 ms, p95 10842.6 ms, max 14944.8 ms
- Tokens over 114/116 calls that reported usage: 105511 in, 41634 out
- Cost: not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|
| ambiguous_date | 6 | 6 | 0 | 0 | 3 | 50.0% |
| british_text | 8 | 8 | 0 | 0 | 6 | 75.0% |
| clean | 14 | 14 | 0 | 0 | 10 | 71.4% |
| junk | 6 | 6 | 0 | 0 | 4 | 66.7% |
| null_date | 4 | 4 | 0 | 0 | 2 | 50.0% |
| null_total | 4 | 4 | 0 | 0 | 4 | 100.0% |
| numeric_date | 8 | 7 | 1 | 0 | 5 | 62.5% |
| ocr_noise | 10 | 10 | 0 | 0 | 2 | 20.0% |
| pdf_multipage | 6 | 6 | 0 | 0 | 6 | 100.0% |
| pdf_scanned | 8 | 7 | 1 | 0 | 5 | 62.5% |
| pdf_text | 10 | 10 | 0 | 0 | 6 | 60.0% |
| photo_jpeg | 10 | 10 | 0 | 0 | 9 | 90.0% |
| photo_png | 10 | 10 | 0 | 0 | 10 | 100.0% |
| unsupported | 10 | 0 | 0 | 10 | 0 | n/a |
| wrong_client | 6 | 6 | 0 | 0 | 4 | 66.7% |
| wrong_year | 6 | 6 | 0 | 0 | 4 | 66.7% |

## Failures and refusals (12)

- `dev-028` [numeric_date] failed: http_error
- `dev-061` [pdf_scanned] failed: http_error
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

## Field errors (34; first 40, all are in report.json)

- `dev-002` [clean] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-005` [clean] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-006` [clean] counterparty: missed, truth 'Linwood Print (SYN)', predicted None
- `dev-014` [clean] counterparty: missed, truth 'Ambrose Trade Supplies (SYN)', predicted None
- `dev-017` [british_text] counterparty: missed, truth 'Tarn Software (SYN)', predicted None
- `dev-022` [british_text] counterparty: missed, truth 'Pellam Fuels (SYN)', predicted None
- `dev-024` [numeric_date] counterparty: wrong_value, truth 'Tarn Software (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-030` [numeric_date] counterparty: missed, truth 'Tarn Software (SYN)', predicted None
- `dev-031` [ocr_noise] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Elmstead Care (5YN)'
- `dev-032` [ocr_noise] counterparty: wrong_value, truth 'Linwood Print (SYN)', predicted 'Linwood Print (5YN)'
- `dev-033` [ocr_noise] counterparty: wrong_value, truth 'Wexley Packaging (SYN)', predicted 'Wex1ey Packaging (5YN)'
- `dev-034` [ocr_noise] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Brook & Ha1e (SYN)'
- `dev-036` [ocr_noise] counterparty: missed, truth 'Halden Tools (SYN)', predicted None
- `dev-038` [ocr_noise] counterparty: wrong_value, truth 'Ambrose Trade Supplies (SYN)', predicted 'Ambrose Trade Supp1ies (SYN)'
- `dev-039` [ocr_noise] counterparty: missed, truth 'Corvin Stationery (SYN)', predicted None
- `dev-040` [ocr_noise] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Dunmore Lettings (5YN)'
- `dev-042` [pdf_text] counterparty: missed, truth 'Wexley Packaging (SYN)', predicted None
- `dev-043` [pdf_text] counterparty: missed, truth 'Pellam Fuels (SYN)', predicted None
- `dev-048` [pdf_text] counterparty: missed, truth 'Linwood Print (SYN)', predicted None
- `dev-049` [pdf_text] counterparty: missed, truth 'Wexley Packaging (SYN)', predicted None
- `dev-058` [pdf_scanned] counterparty: wrong_value, truth 'Greystone Telecom (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-064` [pdf_scanned] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-076` [photo_jpeg] counterparty: missed, truth 'Pellam Fuels (SYN)', predicted None
- `dev-086` [ambiguous_date] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-087` [ambiguous_date] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-089` [ambiguous_date] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-092` [null_date] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-093` [null_date] counterparty: missed, truth 'Ambrose Trade Supplies (SYN)', predicted None
- `dev-101` [wrong_year] counterparty: missed, truth 'Corvin Stationery (SYN)', predicted None
- `dev-103` [wrong_year] counterparty: missed, truth 'Ambrose Trade Supplies (SYN)', predicted None
- `dev-107` [wrong_client] counterparty: missed, truth 'Greystone Telecom (SYN)', predicted None
- `dev-110` [wrong_client] counterparty: wrong_value, truth 'Ambrose Trade Supplies (SYN)', predicted 'Ridgeway Plumbing Ltd (SYNTHETIC)'
- `dev-111` [junk] counterparty: missed, truth "Luigi's Corner", predicted None
- `dev-113` [junk] counterparty: wrong_value, truth 'Odeon Riverside', predicted 'Odeon Riverside (SYN)'

## Issue errors (0)

- none

## Limits of this report

- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
