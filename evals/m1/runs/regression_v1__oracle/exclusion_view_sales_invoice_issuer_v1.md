# Evaluation report: regression_v1 / oracle

> **HARNESS SELF-TEST WITH AN ORACLE PROVIDER. It returns the labels it is handed, so it tests the harness, not any model.**

> **Addendum.** Written 2026-12-09 from this run's raw.jsonl and the manifest it was made on (content sha256 caa3da41b0ee426c). The run's own report.json and report.md are unchanged; this file only adds the view with the documented exclusion removed.

> **Every score is printed twice: raw on all 53 documents, and with 19 documented exclusions removed. See Exclusion below.**

- Run `regression_v1__oracle` at 2026-10-11T18:45:24+00:00; code commit `5f739c3f8a`
- Dataset `regression_v1` (regression), manifest v1, content sha256 `caa3da41b0ee426c`, **53 documents**, synthetic only, client `Evalset Client (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: legacy_by_construction: labels written by scripts/generate_evalset.py (seed 2026) in M0 and left unchanged. Not independently reviewed
- Provider `oracle`, model IDs `oracle-v1`; prompt v2 (system prompt sha256 `9dbd44ffa056d093`)
- Auto-accept confidence floor 0.6 (provisional_default_unset)

## Exclusion (applied at scoring and reporting time only)

- **19 of 53 documents are excluded from the second view** of every score below. The first view is the raw score on all documents.
- They are NOT removed from the set: scoring and reporting only; documents, labels and manifests unchanged. They were sent to the provider like every other document, and they count in the raw view.
- Excluded by category: `{'british_text_date': 3, 'clean': 7, 'clean_img': 2, 'numeric_date': 3, 'ocr_noise': 3, 'ocr_noise_img': 1}`
- List `sales_invoice_issuer_v1` (`data/eval/exclusions/sales_invoice_issuer_v1.json`), decided 2026-12-09 by the owner (decision C), relayed to the build session; 19 documents here.
  - Why: All 61 documents labelled sales_invoice in dev_v1 (42) and regression_v1 (19) print a Customer and a different Billed-to business and name no issuer. The doc_type label (the client's own sale) follows the Customer line and the addressed_to label (the client) follows the Billed-to line; the two lines contradict, so the labels cannot both be what the document says. Their doc_type, counterparty and issue scores measure the fixture defect, not the model.
  - Evidence: `data/eval/exclusions/sales_invoice_issuer_v1_evidence.md`
  - Retired when: Decision A (v4.1) rewrites the sales-invoice fixtures so the client issues and the customer is billed. The rewritten files have new sha256, so this list stops matching and scoring refuses until it is retired in the same reviewed change.
  - Not covered: heldout_v1 was not examined (it is never opened outside a --final run); this list does not cover it.
- Excluded ids (one-line reason for each in the list file): `reg-doc01_sales_invoice_clean`, `reg-doc04_sales_invoice_clean`, `reg-doc07_sales_invoice_clean`, `reg-doc09_sales_invoice_british_text_date`, `reg-doc12_sales_invoice_british_text_date`, `reg-doc15_sales_invoice_british_text_date`, `reg-doc16_sales_invoice_numeric_date`, `reg-doc19_sales_invoice_numeric_date`, `reg-doc22_sales_invoice_numeric_date`, `reg-doc23_sales_invoice_ocr_noise`, `reg-doc26_sales_invoice_ocr_noise`, `reg-doc29_sales_invoice_ocr_noise`, `reg-doc30_sales_invoice_clean_img`, `reg-doc33_sales_invoice_ocr_noise_img`, `reg-doc36_sales_invoice_clean_img`, `reg-doc38_sales_invoice_clean`, `reg-doc41_sales_invoice_clean`, `reg-doc44_sales_invoice_clean`, `reg-doc47_sales_invoice_clean`

## Accounting (every document is in exactly one bucket)

- **all 53 documents (raw)**: manifest total **53** = processed **53** + failed **0** + unsupported **0**. Reconciled: **YES** (processed 53 + failed 0 + unsupported 0 = 53 vs manifest total 53)
  - Expected extractable 53; processing coverage **100.0%** (53/53) (95% CI 93-100%)
  - Expected unsupported 0; refused for the expected reason **0**; not refused or wrong reason **0**
  - Failure and refusal reasons: `{}`
- **excluding 19 (34 left)**: manifest total **34** = processed **34** + failed **0** + unsupported **0**. Reconciled: **YES** (processed 34 + failed 0 + unsupported 0 = 34 vs manifest total 34)
  - Expected extractable 34; processing coverage **100.0%** (34/34) (95% CI 90-100%)
  - Expected unsupported 0; refused for the expected reason **0**; not refused or wrong reason **0**
  - Failure and refusal reasons: `{}`

## Field accuracy

End-to-end divides by all expected-extractable documents in the view (a failure counts as wrong). Conditional divides by processed documents only.

| field | view | correct | of | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|---|---|
| doc_type | all 53 documents (raw) | 53 | 53 | 100.0% (95% CI 93-100%) | 100.0% | 53 | 0 | 0 | 0 | 0 | 0 |
| doc_type | excluding 19 (34 left) | 34 | 34 | 100.0% (95% CI 90-100%) | 100.0% | 34 | 0 | 0 | 0 | 0 | 0 |
| date | all 53 documents (raw) | 53 | 53 | 100.0% (95% CI 93-100%) | 100.0% | 49 | 0 | 0 | 0 | 4 | 0 |
| date | excluding 19 (34 left) | 34 | 34 | 100.0% (95% CI 90-100%) | 100.0% | 30 | 0 | 0 | 0 | 4 | 0 |
| total | all 53 documents (raw) | 53 | 53 | 100.0% (95% CI 93-100%) | 100.0% | 49 | 0 | 0 | 0 | 4 | 0 |
| total | excluding 19 (34 left) | 34 | 34 | 100.0% (95% CI 90-100%) | 100.0% | 30 | 0 | 0 | 0 | 4 | 0 |
| counterparty | all 53 documents (raw) | 53 | 53 | 100.0% (95% CI 93-100%) | 100.0% | 49 | 0 | 0 | 0 | 4 | 0 |
| counterparty | excluding 19 (34 left) | 34 | 34 | 100.0% (95% CI 90-100%) | 100.0% | 30 | 0 | 0 | 0 | 4 | 0 |
| counterparty_as_printed | all 53 documents (raw) | 50 | 53 | 94.3% (95% CI 85-98%) | 94.3% | 46 | 3 | 0 | 0 | 4 | 0 |
| counterparty_as_printed | excluding 19 (34 left) | 34 | 34 | 100.0% (95% CI 90-100%) | 100.0% | 30 | 0 | 0 | 0 | 4 | 0 |

- **All four fields correct, all 53 documents (raw):** 53/53 end-to-end = **100.0%** (95% CI 93-100%); conditional on processed = 100.0%.
- **All four fields correct, excluding 19 (34 left):** 34/34 end-to-end = **100.0%** (95% CI 90-100%); conditional on processed = 100.0%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| view | true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|---|
| all 53 documents (raw) | none | 37 | 0 | 0 | 0 | 0 |
| all 53 documents (raw) | wrong_year | 0 | 6 | 0 | 0 | 0 |
| all 53 documents (raw) | wrong_client | 0 | 0 | 6 | 0 | 0 |
| all 53 documents (raw) | not_a_business_doc | 0 | 0 | 0 | 4 | 0 |
| excluding 19 (34 left) | none | 22 | 0 | 0 | 0 | 0 |
| excluding 19 (34 left) | wrong_year | 0 | 4 | 0 | 0 | 0 |
| excluding 19 (34 left) | wrong_client | 0 | 0 | 4 | 0 | 0 |
| excluding 19 (34 left) | not_a_business_doc | 0 | 0 | 0 | 4 | 0 |

| class | view | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|---|
| none | all 53 documents (raw) | 37 | 37 | 37 | 100.0% | 100.0% | 100.0% |
| none | excluding 19 (34 left) | 22 | 22 | 22 | 100.0% | 100.0% | 100.0% |
| wrong_year | all 53 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_year | excluding 19 (34 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| wrong_client | all 53 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_client | excluding 19 (34 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | all 53 documents (raw) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | excluding 19 (34 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |

- **all 53 documents (raw)**: real problem called fine (safety-relevant) **0/16** = 0.0% of processed problem documents; false alarm (fine document flagged) 0/37 = 0.0%
- **excluding 19 (34 left)**: real problem called fine (safety-relevant) **0/12** = 0.0% of processed problem documents; false alarm (fine document flagged) 0/22 = 0.0%

## Review load and silent errors

- **all 53 documents (raw)**: auto-accepted **37**; sent to a person **16**; review rate **30.2%**; silent errors (auto-accepted but wrong) **1** = 2.7% of auto-accepted, 1.9% of all documents
- **excluding 19 (34 left)**: auto-accepted **22**; sent to a person **12**; review rate **35.3%**; silent errors (auto-accepted but wrong) **1** = 4.5% of auto-accepted, 2.9% of all documents
- Definition: auto-accepted = processed, doc_type not 'other', date/total/counterparty all non-null, issue check says none, min confidence >= tau; everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- **all 53 documents (raw)**: latency over 53 provider calls p50 0.0 ms, p95 0.2 ms, max 0.3 ms; tokens over 0/53 calls that reported usage 0 in, 0 out; cost not computed. no prices supplied: cost not computed (nothing is invented)
- **excluding 19 (34 left)**: latency over 34 provider calls p50 0.0 ms, p95 0.3 ms, max 0.3 ms; tokens over 0/34 calls that reported usage 0 in, 0 out; cost not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | view | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|---|
| british_text_date | all 53 documents (raw) | 7 | 7 | 0 | 0 | 7 | 100.0% |
| british_text_date | excluding 19 (34 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| clean | all 53 documents (raw) | 20 | 20 | 0 | 0 | 20 | 100.0% |
| clean | excluding 19 (34 left) | 13 | 13 | 0 | 0 | 13 | 100.0% |
| clean_img | all 53 documents (raw) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| clean_img | excluding 19 (34 left) | 2 | 2 | 0 | 0 | 2 | 100.0% |
| junk | all 53 documents (raw) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| junk | excluding 19 (34 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| numeric_date | all 53 documents (raw) | 7 | 7 | 0 | 0 | 7 | 100.0% |
| numeric_date | excluding 19 (34 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| ocr_noise | all 53 documents (raw) | 7 | 7 | 0 | 0 | 7 | 100.0% |
| ocr_noise | excluding 19 (34 left) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| ocr_noise_img | all 53 documents (raw) | 4 | 4 | 0 | 0 | 4 | 100.0% |
| ocr_noise_img | excluding 19 (34 left) | 3 | 3 | 0 | 0 | 3 | 100.0% |

## Failures and refusals (0 raw) Ids marked **[excluded]** count in the raw view only.

- none

## Field errors (0 raw; first 40, all are in report.json) Ids marked **[excluded]** count in the raw view only.

- none

## Issue errors (0 raw) Ids marked **[excluded]** count in the raw view only.

- none

## Limits of this report

- **Exclusion:** 19 documents are left out of the second view of every score (lists: `sales_invoice_issuer_v1` of 2026-12-09). The first view always includes them. Neither view alone is the whole picture.
- **Product limit (not a fixture issue):** The product has no issuer field, so it cannot distinguish a document the client issued from one addressed to the client. This holds whatever happens to the fixtures, and is the finding carried into v4.1.
- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
