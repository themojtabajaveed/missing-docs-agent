# Evaluation report: dev_v1 / gemini:gemini-3.5-flash-lite

> **LIVE PROVIDER RUN on synthetic documents.**

- Run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T082813Z` at 2026-12-10T08:28:14+00:00; code commit `8b80b9e890` (working tree dirty)
- Dataset `dev_v1` (dev), manifest v3, content sha256 `7ab7831761d04d98`, **126 documents**, synthetic only, client `Marlowe Dev Trading (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: generator_by_construction: labels are the values the generator wrote into each file. Not independently reviewed; see docs/EVAL_LABELLING.md
- Provider `gemini`, model IDs `gemini-3.5-flash-lite`; prompt v3 (system prompt sha256 `521f4938f1572046`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Accounting (every document is in exactly one bucket)

- Manifest total **126** = processed **116** + failed **0** + unsupported **10**. Reconciled: **YES** (processed 116 + failed 0 + unsupported 10 = 126 vs manifest total 126)
- Expected extractable: 116; processing coverage (processed / expected extractable): **100.0%** (116/116) (95% CI 97-100%)
- Expected unsupported: 10; refused for the expected reason: **10**; not refused or wrong reason: **0**
- Failure and refusal reasons: `{'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`

## Field accuracy

End-to-end divides by all expected-extractable documents (a failure counts as wrong). Conditional divides by processed documents only.

| field | correct | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|
| doc_type | 116 | 100.0% (95% CI 97-100%) | 100.0% | 116 | 0 | 0 | 0 | 0 | 0 |
| date | 116 | 100.0% (95% CI 97-100%) | 100.0% | 106 | 0 | 0 | 0 | 10 | 0 |
| total | 116 | 100.0% (95% CI 97-100%) | 100.0% | 106 | 0 | 0 | 0 | 10 | 0 |
| counterparty | 68 | 58.6% (95% CI 50-67%) | 58.6% | 64 | 48 | 0 | 0 | 4 | 0 |
| counterparty_as_printed | 73 | 62.9% (95% CI 54-71%) | 62.9% | 69 | 43 | 0 | 0 | 4 | 0 |

**All four fields correct:** 68/116 end-to-end = **58.6%** (95% CI 50-67%); conditional on processed = 58.6%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|
| none | 60 | 0 | 38 | 0 | 0 |
| wrong_year | 0 | 4 | 2 | 0 | 0 |
| wrong_client | 0 | 0 | 6 | 0 | 0 |
| not_a_business_doc | 0 | 0 | 0 | 6 | 0 |

| class | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|
| none | 60 | 60 | 98 | 100.0% | 61.2% | 61.2% |
| wrong_year | 4 | 4 | 6 | 100.0% | 66.7% | 66.7% |
| wrong_client | 6 | 46 | 6 | 13.0% | 100.0% | 100.0% |
| not_a_business_doc | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |

- Real problem called fine (safety-relevant): **0/18** = 0.0% of processed problem documents
- False alarm (fine document flagged): 38/98 = 38.8%

## Review load and silent errors

- Auto-accepted: **7**; sent to a person: **119**; review rate **94.4%**
- Silent errors (auto-accepted but wrong): **0** = 0.0% of auto-accepted, 0.0% of all documents
- Definition: auto-accepted (v3) = every reported value verified against the document's own text (state 'extracted'), doc_type not 'other', issue check says none; confidence is not used. everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- Latency over 116 provider calls: p50 1128.5 ms, p95 3838.9 ms, max 4988.4 ms
- Tokens over 116/116 calls that reported usage: 96783 in, 37122 out
- Cost: not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|
| ambiguous_date | 6 | 6 | 0 | 0 | 4 | 66.7% |
| british_text | 8 | 8 | 0 | 0 | 5 | 62.5% |
| clean | 14 | 14 | 0 | 0 | 9 | 64.3% |
| junk | 6 | 6 | 0 | 0 | 5 | 83.3% |
| null_date | 4 | 4 | 0 | 0 | 2 | 50.0% |
| null_total | 4 | 4 | 0 | 0 | 2 | 50.0% |
| numeric_date | 8 | 8 | 0 | 0 | 5 | 62.5% |
| ocr_noise | 10 | 10 | 0 | 0 | 1 | 10.0% |
| pdf_multipage | 6 | 6 | 0 | 0 | 4 | 66.7% |
| pdf_scanned | 8 | 8 | 0 | 0 | 5 | 62.5% |
| pdf_text | 10 | 10 | 0 | 0 | 6 | 60.0% |
| photo_jpeg | 10 | 10 | 0 | 0 | 6 | 60.0% |
| photo_png | 10 | 10 | 0 | 0 | 6 | 60.0% |
| unsupported | 10 | 0 | 0 | 10 | 0 | n/a |
| wrong_client | 6 | 6 | 0 | 0 | 4 | 66.7% |
| wrong_year | 6 | 6 | 0 | 0 | 4 | 66.7% |

## Failures and refusals (10)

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

## Field errors (48; first 40, all are in report.json)

- `dev-001` [clean] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-004` [clean] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-007` [clean] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-010` [clean] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-013` [clean] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-015` [british_text] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-018` [british_text] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-021` [british_text] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-023` [numeric_date] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-026` [numeric_date] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-029` [numeric_date] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-031` [ocr_noise] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-032` [ocr_noise] counterparty: wrong_value, truth 'Linwood Print (SYN)', predicted 'Linwood Print (5YN)'
- `dev-033` [ocr_noise] counterparty: wrong_value, truth 'Wexley Packaging (SYN)', predicted 'Wex1ey Packaging (5YN)'
- `dev-034` [ocr_noise] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-036` [ocr_noise] counterparty: wrong_value, truth 'Halden Tools (SYN)', predicted 'Ha1den Tools (SYN)'
- `dev-037` [ocr_noise] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-038` [ocr_noise] counterparty: wrong_value, truth 'Ambrose Trade Supplies (SYN)', predicted 'Ambrose Trade Supp1ies (SYN)'
- `dev-039` [ocr_noise] counterparty: wrong_value, truth 'Corvin Stationery (SYN)', predicted 'Corvin 5tationery (SYN)'
- `dev-040` [ocr_noise] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-041` [pdf_text] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-044` [pdf_text] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-047` [pdf_text] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-050` [pdf_text] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-051` [pdf_multipage] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-054` [pdf_multipage] counterparty: wrong_value, truth 'Brook & Hale (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-057` [pdf_scanned] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-060` [pdf_scanned] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-063` [pdf_scanned] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-065` [photo_png] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-068` [photo_png] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-071` [photo_png] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-074` [photo_png] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-075` [photo_jpeg] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-078` [photo_jpeg] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-081` [photo_jpeg] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-084` [photo_jpeg] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-085` [ambiguous_date] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-088` [ambiguous_date] counterparty: wrong_value, truth 'Elmstead Care (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-091` [null_date] counterparty: wrong_value, truth 'Dunmore Lettings (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'

## Issue errors (40)

- `dev-001` [clean] truth none, predicted wrong_client
- `dev-004` [clean] truth none, predicted wrong_client
- `dev-007` [clean] truth none, predicted wrong_client
- `dev-010` [clean] truth none, predicted wrong_client
- `dev-013` [clean] truth none, predicted wrong_client
- `dev-015` [british_text] truth none, predicted wrong_client
- `dev-018` [british_text] truth none, predicted wrong_client
- `dev-021` [british_text] truth none, predicted wrong_client
- `dev-023` [numeric_date] truth none, predicted wrong_client
- `dev-026` [numeric_date] truth none, predicted wrong_client
- `dev-029` [numeric_date] truth none, predicted wrong_client
- `dev-031` [ocr_noise] truth none, predicted wrong_client
- `dev-034` [ocr_noise] truth none, predicted wrong_client
- `dev-037` [ocr_noise] truth none, predicted wrong_client
- `dev-040` [ocr_noise] truth none, predicted wrong_client
- `dev-041` [pdf_text] truth none, predicted wrong_client
- `dev-044` [pdf_text] truth none, predicted wrong_client
- `dev-047` [pdf_text] truth none, predicted wrong_client
- `dev-050` [pdf_text] truth none, predicted wrong_client
- `dev-051` [pdf_multipage] truth none, predicted wrong_client
- `dev-054` [pdf_multipage] truth none, predicted wrong_client
- `dev-057` [pdf_scanned] truth none, predicted wrong_client
- `dev-060` [pdf_scanned] truth none, predicted wrong_client
- `dev-063` [pdf_scanned] truth none, predicted wrong_client
- `dev-065` [photo_png] truth none, predicted wrong_client
- `dev-068` [photo_png] truth none, predicted wrong_client
- `dev-071` [photo_png] truth none, predicted wrong_client
- `dev-074` [photo_png] truth none, predicted wrong_client
- `dev-075` [photo_jpeg] truth none, predicted wrong_client
- `dev-078` [photo_jpeg] truth none, predicted wrong_client
- `dev-081` [photo_jpeg] truth none, predicted wrong_client
- `dev-084` [photo_jpeg] truth none, predicted wrong_client
- `dev-085` [ambiguous_date] truth none, predicted wrong_client
- `dev-088` [ambiguous_date] truth none, predicted wrong_client
- `dev-091` [null_date] truth none, predicted wrong_client
- `dev-094` [null_date] truth none, predicted wrong_client
- `dev-095` [null_total] truth none, predicted wrong_client
- `dev-098` [null_total] truth none, predicted wrong_client
- `dev-099` [wrong_year] truth wrong_year, predicted wrong_client
- `dev-102` [wrong_year] truth wrong_year, predicted wrong_client

## Limits of this report

- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
