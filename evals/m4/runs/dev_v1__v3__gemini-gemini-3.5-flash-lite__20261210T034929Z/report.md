# Evaluation report: dev_v1 / gemini:gemini-3.5-flash-lite

> **LIVE PROVIDER RUN on synthetic documents.**

- Run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T034929Z` at 2026-12-10T03:49:29+00:00; code commit `8b80b9e890` (working tree dirty)
- Dataset `dev_v1` (dev), manifest v3, content sha256 `7ab7831761d04d98`, **126 documents**, synthetic only, client `Marlowe Dev Trading (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: generator_by_construction: labels are the values the generator wrote into each file. Not independently reviewed; see docs/EVAL_LABELLING.md
- Provider `gemini`, model IDs `gemini-3.5-flash-lite`; prompt v3 (system prompt sha256 `521f4938f1572046`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Accounting (every document is in exactly one bucket)

- Manifest total **126** = processed **7** + failed **109** + unsupported **10**. Reconciled: **YES** (processed 7 + failed 109 + unsupported 10 = 126 vs manifest total 126)
- Expected extractable: 116; processing coverage (processed / expected extractable): **6.0%** (7/116) (95% CI 3-12%)
- Expected unsupported: 10; refused for the expected reason: **10**; not refused or wrong reason: **0**
- Failure and refusal reasons: `{'failed': {'http_error': 109}, 'unsupported': {'corrupt_file': 3, 'unsupported_type': 4, 'encrypted_pdf': 2, 'too_many_pages': 1}}`

## Field accuracy

End-to-end divides by all expected-extractable documents (a failure counts as wrong). Conditional divides by processed documents only.

| field | correct | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|
| doc_type | 7 | 6.0% (95% CI 3-12%) | 100.0% | 7 | 0 | 0 | 0 | 0 | 109 |
| date | 7 | 6.0% (95% CI 3-12%) | 100.0% | 7 | 0 | 0 | 0 | 0 | 109 |
| total | 7 | 6.0% (95% CI 3-12%) | 100.0% | 7 | 0 | 0 | 0 | 0 | 109 |
| counterparty | 3 | 2.6% (95% CI 1-7%) | 42.9% | 3 | 4 | 0 | 0 | 0 | 109 |
| counterparty_as_printed | 3 | 2.6% (95% CI 1-7%) | 42.9% | 3 | 4 | 0 | 0 | 0 | 109 |

**All four fields correct:** 3/116 end-to-end = **2.6%** (95% CI 1-7%); conditional on processed = 42.9%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|
| none | 3 | 0 | 4 | 0 | 91 |
| wrong_year | 0 | 0 | 0 | 0 | 6 |
| wrong_client | 0 | 0 | 0 | 0 | 6 |
| not_a_business_doc | 0 | 0 | 0 | 0 | 6 |

| class | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|
| none | 3 | 3 | 98 | 100.0% | 3.1% | 42.9% |
| wrong_year | 0 | 0 | 6 | n/a | 0.0% | n/a |
| wrong_client | 0 | 4 | 6 | 0.0% | 0.0% | n/a |
| not_a_business_doc | 0 | 0 | 6 | n/a | 0.0% | n/a |

- Real problem called fine (safety-relevant): **0/0** = n/a of processed problem documents
- False alarm (fine document flagged): 4/7 = 57.1%

## Review load and silent errors

- Auto-accepted: **1**; sent to a person: **125**; review rate **99.2%**
- Silent errors (auto-accepted but wrong): **0** = 0.0% of auto-accepted, 0.0% of all documents
- Definition: auto-accepted (v3) = every reported value verified against the document's own text (state 'extracted'), doc_type not 'other', issue check says none; confidence is not used. everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- Latency over 116 provider calls: p50 79.7 ms, p95 998.9 ms, max 1404.6 ms
- Tokens over 7/116 calls that reported usage: 4245 in, 2319 out
- Cost: not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|
| ambiguous_date | 6 | 0 | 6 | 0 | 0 | 0.0% |
| british_text | 8 | 1 | 7 | 0 | 1 | 12.5% |
| clean | 14 | 6 | 8 | 0 | 2 | 14.3% |
| junk | 6 | 0 | 6 | 0 | 0 | 0.0% |
| null_date | 4 | 0 | 4 | 0 | 0 | 0.0% |
| null_total | 4 | 0 | 4 | 0 | 0 | 0.0% |
| numeric_date | 8 | 0 | 8 | 0 | 0 | 0.0% |
| ocr_noise | 10 | 0 | 10 | 0 | 0 | 0.0% |
| pdf_multipage | 6 | 0 | 6 | 0 | 0 | 0.0% |
| pdf_scanned | 8 | 0 | 8 | 0 | 0 | 0.0% |
| pdf_text | 10 | 0 | 10 | 0 | 0 | 0.0% |
| photo_jpeg | 10 | 0 | 10 | 0 | 0 | 0.0% |
| photo_png | 10 | 0 | 10 | 0 | 0 | 0.0% |
| unsupported | 10 | 0 | 0 | 10 | 0 | n/a |
| wrong_client | 6 | 0 | 6 | 0 | 0 | 0.0% |
| wrong_year | 6 | 0 | 6 | 0 | 0 | 0.0% |

## Failures and refusals (119)

- `dev-003` [clean] failed: http_error
- `dev-005` [clean] failed: http_error
- `dev-006` [clean] failed: http_error
- `dev-007` [clean] failed: http_error
- `dev-008` [clean] failed: http_error
- `dev-009` [clean] failed: http_error
- `dev-011` [clean] failed: http_error
- `dev-012` [clean] failed: http_error
- `dev-015` [british_text] failed: http_error
- `dev-016` [british_text] failed: http_error
- `dev-018` [british_text] failed: http_error
- `dev-019` [british_text] failed: http_error
- `dev-020` [british_text] failed: http_error
- `dev-021` [british_text] failed: http_error
- `dev-022` [british_text] failed: http_error
- `dev-023` [numeric_date] failed: http_error
- `dev-024` [numeric_date] failed: http_error
- `dev-025` [numeric_date] failed: http_error
- `dev-026` [numeric_date] failed: http_error
- `dev-027` [numeric_date] failed: http_error
- `dev-028` [numeric_date] failed: http_error
- `dev-029` [numeric_date] failed: http_error
- `dev-030` [numeric_date] failed: http_error
- `dev-031` [ocr_noise] failed: http_error
- `dev-032` [ocr_noise] failed: http_error
- `dev-033` [ocr_noise] failed: http_error
- `dev-034` [ocr_noise] failed: http_error
- `dev-035` [ocr_noise] failed: http_error
- `dev-036` [ocr_noise] failed: http_error
- `dev-037` [ocr_noise] failed: http_error
- `dev-038` [ocr_noise] failed: http_error
- `dev-039` [ocr_noise] failed: http_error
- `dev-040` [ocr_noise] failed: http_error
- `dev-041` [pdf_text] failed: http_error
- `dev-042` [pdf_text] failed: http_error
- `dev-043` [pdf_text] failed: http_error
- `dev-044` [pdf_text] failed: http_error
- `dev-045` [pdf_text] failed: http_error
- `dev-046` [pdf_text] failed: http_error
- `dev-047` [pdf_text] failed: http_error
- `dev-048` [pdf_text] failed: http_error
- `dev-049` [pdf_text] failed: http_error
- `dev-050` [pdf_text] failed: http_error
- `dev-051` [pdf_multipage] failed: http_error
- `dev-052` [pdf_multipage] failed: http_error
- `dev-053` [pdf_multipage] failed: http_error
- `dev-054` [pdf_multipage] failed: http_error
- `dev-055` [pdf_multipage] failed: http_error
- `dev-056` [pdf_multipage] failed: http_error
- `dev-057` [pdf_scanned] failed: http_error
- `dev-058` [pdf_scanned] failed: http_error
- `dev-059` [pdf_scanned] failed: http_error
- `dev-060` [pdf_scanned] failed: http_error
- `dev-061` [pdf_scanned] failed: http_error
- `dev-062` [pdf_scanned] failed: http_error
- `dev-063` [pdf_scanned] failed: http_error
- `dev-064` [pdf_scanned] failed: http_error
- `dev-065` [photo_png] failed: http_error
- `dev-066` [photo_png] failed: http_error
- `dev-067` [photo_png] failed: http_error
- `dev-068` [photo_png] failed: http_error
- `dev-069` [photo_png] failed: http_error
- `dev-070` [photo_png] failed: http_error
- `dev-071` [photo_png] failed: http_error
- `dev-072` [photo_png] failed: http_error
- `dev-073` [photo_png] failed: http_error
- `dev-074` [photo_png] failed: http_error
- `dev-075` [photo_jpeg] failed: http_error
- `dev-076` [photo_jpeg] failed: http_error
- `dev-077` [photo_jpeg] failed: http_error
- `dev-078` [photo_jpeg] failed: http_error
- `dev-079` [photo_jpeg] failed: http_error
- `dev-080` [photo_jpeg] failed: http_error
- `dev-081` [photo_jpeg] failed: http_error
- `dev-082` [photo_jpeg] failed: http_error
- `dev-083` [photo_jpeg] failed: http_error
- `dev-084` [photo_jpeg] failed: http_error
- `dev-085` [ambiguous_date] failed: http_error
- `dev-086` [ambiguous_date] failed: http_error
- `dev-087` [ambiguous_date] failed: http_error
- `dev-088` [ambiguous_date] failed: http_error
- `dev-089` [ambiguous_date] failed: http_error
- `dev-090` [ambiguous_date] failed: http_error
- `dev-091` [null_date] failed: http_error
- `dev-092` [null_date] failed: http_error
- `dev-093` [null_date] failed: http_error
- `dev-094` [null_date] failed: http_error
- `dev-095` [null_total] failed: http_error
- `dev-096` [null_total] failed: http_error
- `dev-097` [null_total] failed: http_error
- `dev-098` [null_total] failed: http_error
- `dev-099` [wrong_year] failed: http_error
- `dev-100` [wrong_year] failed: http_error
- `dev-101` [wrong_year] failed: http_error
- `dev-102` [wrong_year] failed: http_error
- `dev-103` [wrong_year] failed: http_error
- `dev-104` [wrong_year] failed: http_error
- `dev-105` [wrong_client] failed: http_error
- `dev-106` [wrong_client] failed: http_error
- `dev-107` [wrong_client] failed: http_error
- `dev-108` [wrong_client] failed: http_error
- `dev-109` [wrong_client] failed: http_error
- `dev-110` [wrong_client] failed: http_error
- `dev-111` [junk] failed: http_error
- `dev-112` [junk] failed: http_error
- `dev-113` [junk] failed: http_error
- `dev-114` [junk] failed: http_error
- `dev-115` [junk] failed: http_error
- `dev-116` [junk] failed: http_error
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

- `dev-001` [clean] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-004` [clean] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-010` [clean] counterparty: wrong_value, truth 'Cardew Dental (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'
- `dev-013` [clean] counterparty: wrong_value, truth 'Ashby Surveyors (SYN)', predicted 'Marlowe Dev Trading (SYNTHETIC)'

## Issue errors (4)

- `dev-001` [clean] truth none, predicted wrong_client
- `dev-004` [clean] truth none, predicted wrong_client
- `dev-010` [clean] truth none, predicted wrong_client
- `dev-013` [clean] truth none, predicted wrong_client

## Limits of this report

- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
