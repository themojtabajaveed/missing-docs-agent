# Evaluation report: regression_v1 / regex_baseline

> **OFFLINE REGEX BASELINE. This is not an AI model and says nothing about LLM accuracy; it is a floor and a harness check.**

> **Addendum.** Written 2026-12-09 from this run's raw.jsonl and the manifest it was made on (content sha256 caa3da41b0ee426c). The run's own report.json and report.md are unchanged; this file only adds the view with the documented exclusion removed.

> **Every score is printed twice: raw on all 53 documents, and with 19 documented exclusions removed. See Exclusion below.**

- Run `regression_v1__regex_baseline` at 2026-10-11T18:45:23+00:00; code commit `5f739c3f8a`
- Dataset `regression_v1` (regression), manifest v1, content sha256 `caa3da41b0ee426c`, **53 documents**, synthetic only, client `Evalset Client (SYNTHETIC)`, period 2025-04-06 to 2026-04-05
- Labels: legacy_by_construction: labels written by scripts/generate_evalset.py (seed 2026) in M0 and left unchanged. Not independently reviewed
- Provider `regex_baseline`, model IDs `None`; prompt v2 (system prompt sha256 `9dbd44ffa056d093`)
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

- **all 53 documents (raw)**: manifest total **53** = processed **35** + failed **18** + unsupported **0**. Reconciled: **YES** (processed 35 + failed 18 + unsupported 0 = 53 vs manifest total 53)
  - Expected extractable 53; processing coverage **66.0%** (35/53) (95% CI 53-77%)
  - Expected unsupported 0; refused for the expected reason **0**; not refused or wrong reason **0**
  - Failure and refusal reasons: `{'failed': {'schema_invalid': 10, 'provider_cannot_take_input': 8}}`
- **excluding 19 (34 left)**: manifest total **34** = processed **22** + failed **12** + unsupported **0**. Reconciled: **YES** (processed 22 + failed 12 + unsupported 0 = 34 vs manifest total 34)
  - Expected extractable 34; processing coverage **64.7%** (22/34) (95% CI 48-79%)
  - Expected unsupported 0; refused for the expected reason **0**; not refused or wrong reason **0**
  - Failure and refusal reasons: `{'failed': {'schema_invalid': 7, 'provider_cannot_take_input': 5}}`

## Field accuracy

End-to-end divides by all expected-extractable documents in the view (a failure counts as wrong). Conditional divides by processed documents only.

| field | view | correct | of | end-to-end | conditional | correct value | wrong value | hallucinated | missed | correct null | no prediction |
|---|---|---|---|---|---|---|---|---|---|---|---|
| doc_type | all 53 documents (raw) | 35 | 53 | 66.0% (95% CI 53-77%) | 100.0% | 35 | 0 | 0 | 0 | 0 | 18 |
| doc_type | excluding 19 (34 left) | 22 | 34 | 64.7% (95% CI 48-79%) | 100.0% | 22 | 0 | 0 | 0 | 0 | 12 |
| date | all 53 documents (raw) | 21 | 53 | 39.6% (95% CI 28-53%) | 60.0% | 21 | 0 | 0 | 14 | 0 | 18 |
| date | excluding 19 (34 left) | 14 | 34 | 41.2% (95% CI 26-58%) | 63.6% | 14 | 0 | 0 | 8 | 0 | 12 |
| total | all 53 documents (raw) | 27 | 53 | 50.9% (95% CI 38-64%) | 77.1% | 27 | 0 | 0 | 8 | 0 | 18 |
| total | excluding 19 (34 left) | 17 | 34 | 50.0% (95% CI 34-66%) | 77.3% | 17 | 0 | 0 | 5 | 0 | 12 |
| counterparty | all 53 documents (raw) | 35 | 53 | 66.0% (95% CI 53-77%) | 100.0% | 35 | 0 | 0 | 0 | 0 | 18 |
| counterparty | excluding 19 (34 left) | 22 | 34 | 64.7% (95% CI 48-79%) | 100.0% | 22 | 0 | 0 | 0 | 0 | 12 |
| counterparty_as_printed | all 53 documents (raw) | 35 | 53 | 66.0% (95% CI 53-77%) | 100.0% | 35 | 0 | 0 | 0 | 0 | 18 |
| counterparty_as_printed | excluding 19 (34 left) | 22 | 34 | 64.7% (95% CI 48-79%) | 100.0% | 22 | 0 | 0 | 0 | 0 | 12 |

- **All four fields correct, all 53 documents (raw):** 20/53 end-to-end = **37.7%** (95% CI 26-51%); conditional on processed = 57.1%.
- **All four fields correct, excluding 19 (34 left):** 13/34 end-to-end = **38.2%** (95% CI 24-55%); conditional on processed = 59.1%.

## Issue detection (wrong year / wrong client / not a business document)

Rows are the true issue, columns the predicted one (from the rule check on the extraction).

| view | true \ predicted | none | wrong_year | wrong_client | not_a_business_doc | no_prediction |
|---|---|---|---|---|---|---|
| all 53 documents (raw) | none | 23 | 0 | 0 | 0 | 14 |
| all 53 documents (raw) | wrong_year | 0 | 6 | 0 | 0 | 0 |
| all 53 documents (raw) | wrong_client | 0 | 0 | 6 | 0 | 0 |
| all 53 documents (raw) | not_a_business_doc | 0 | 0 | 0 | 0 | 4 |
| excluding 19 (34 left) | none | 14 | 0 | 0 | 0 | 8 |
| excluding 19 (34 left) | wrong_year | 0 | 4 | 0 | 0 | 0 |
| excluding 19 (34 left) | wrong_client | 0 | 0 | 4 | 0 | 0 |
| excluding 19 (34 left) | not_a_business_doc | 0 | 0 | 0 | 0 | 4 |

| class | view | TP | predicted | truth | precision | recall (end-to-end) | recall (conditional) |
|---|---|---|---|---|---|---|---|
| none | all 53 documents (raw) | 23 | 23 | 37 | 100.0% | 62.2% | 100.0% |
| none | excluding 19 (34 left) | 14 | 14 | 22 | 100.0% | 63.6% | 100.0% |
| wrong_year | all 53 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_year | excluding 19 (34 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| wrong_client | all 53 documents (raw) | 6 | 6 | 6 | 100.0% | 100.0% | 100.0% |
| wrong_client | excluding 19 (34 left) | 4 | 4 | 4 | 100.0% | 100.0% | 100.0% |
| not_a_business_doc | all 53 documents (raw) | 0 | 0 | 4 | n/a | 0.0% | n/a |
| not_a_business_doc | excluding 19 (34 left) | 0 | 0 | 4 | n/a | 0.0% | n/a |

- **all 53 documents (raw)**: real problem called fine (safety-relevant) **0/12** = 0.0% of processed problem documents; false alarm (fine document flagged) 0/23 = 0.0%
- **excluding 19 (34 left)**: real problem called fine (safety-relevant) **0/8** = 0.0% of processed problem documents; false alarm (fine document flagged) 0/14 = 0.0%

## Review load and silent errors

- **all 53 documents (raw)**: auto-accepted **8**; sent to a person **45**; review rate **84.9%**; silent errors (auto-accepted but wrong) **0** = 0.0% of auto-accepted, 0.0% of all documents
- **excluding 19 (34 left)**: auto-accepted **5**; sent to a person **29**; review rate **85.3%**; silent errors (auto-accepted but wrong) **0** = 0.0% of auto-accepted, 0.0% of all documents
- Definition: auto-accepted = processed, doc_type not 'other', date/total/counterparty all non-null, issue check says none, min confidence >= tau; everything else (incl. failures and refusals) goes to a person. silent error = auto-accepted but any field wrong or issue wrong

## Latency, tokens, cost

- **all 53 documents (raw)**: latency over 45 provider calls p50 0.0 ms, p95 0.1 ms, max 0.6 ms; tokens over 0/45 calls that reported usage 0 in, 0 out; cost not computed. no prices supplied: cost not computed (nothing is invented)
- **excluding 19 (34 left)**: latency over 29 provider calls p50 0.0 ms, p95 0.1 ms, max 0.1 ms; tokens over 0/29 calls that reported usage 0 in, 0 out; cost not computed. no prices supplied: cost not computed (nothing is invented)

## By category

| category | view | n | processed | failed | unsupported | all fields correct | accuracy (end-to-end) |
|---|---|---|---|---|---|---|---|
| british_text_date | all 53 documents (raw) | 7 | 7 | 0 | 0 | 0 | 0.0% |
| british_text_date | excluding 19 (34 left) | 4 | 4 | 0 | 0 | 0 | 0.0% |
| clean | all 53 documents (raw) | 20 | 20 | 0 | 0 | 20 | 100.0% |
| clean | excluding 19 (34 left) | 13 | 13 | 0 | 0 | 13 | 100.0% |
| clean_img | all 53 documents (raw) | 4 | 0 | 4 | 0 | 0 | 0.0% |
| clean_img | excluding 19 (34 left) | 2 | 0 | 2 | 0 | 0 | 0.0% |
| junk | all 53 documents (raw) | 4 | 0 | 4 | 0 | 0 | 0.0% |
| junk | excluding 19 (34 left) | 4 | 0 | 4 | 0 | 0 | 0.0% |
| numeric_date | all 53 documents (raw) | 7 | 7 | 0 | 0 | 0 | 0.0% |
| numeric_date | excluding 19 (34 left) | 4 | 4 | 0 | 0 | 0 | 0.0% |
| ocr_noise | all 53 documents (raw) | 7 | 1 | 6 | 0 | 0 | 0.0% |
| ocr_noise | excluding 19 (34 left) | 4 | 1 | 3 | 0 | 0 | 0.0% |
| ocr_noise_img | all 53 documents (raw) | 4 | 0 | 4 | 0 | 0 | 0.0% |
| ocr_noise_img | excluding 19 (34 left) | 3 | 0 | 3 | 0 | 0 | 0.0% |

## Failures and refusals (18 raw) Ids marked **[excluded]** count in the raw view only.

- `reg-doc23_sales_invoice_ocr_noise` **[excluded]** [ocr_noise] failed: schema_invalid - doc_type 'sales_inv0ice' not in vocabulary
- `reg-doc24_purchase_invoice_ocr_noise` [ocr_noise] failed: schema_invalid - doc_type 'purchase_inv0ice' not in vocabulary
- `reg-doc26_sales_invoice_ocr_noise` **[excluded]** [ocr_noise] failed: schema_invalid - doc_type 'sales_inv0ice' not in vocabulary
- `reg-doc27_purchase_invoice_ocr_noise` [ocr_noise] failed: schema_invalid - doc_type 'purcha5e_invoice' not in vocabulary
- `reg-doc28_purchase_receipt_ocr_noise` [ocr_noise] failed: schema_invalid - doc_type 'purcha5e_receipt' not in vocabulary
- `reg-doc29_sales_invoice_ocr_noise` **[excluded]** [ocr_noise] failed: schema_invalid - doc_type 'sales_inv0ice' not in vocabulary
- `reg-doc30_sales_invoice_clean_img` **[excluded]** [clean_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc31_purchase_invoice_clean_img` [clean_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc32_purchase_receipt_ocr_noise_img` [ocr_noise_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc33_sales_invoice_ocr_noise_img` **[excluded]** [ocr_noise_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc34_purchase_invoice_ocr_noise_img` [ocr_noise_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc35_purchase_receipt_ocr_noise_img` [ocr_noise_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc36_sales_invoice_clean_img` **[excluded]** [clean_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc37_purchase_invoice_clean_img` [clean_img] failed: provider_cannot_take_input - provider 'regex_baseline' does not accept image/png; nothing was sent
- `reg-doc50_other_junk` [junk] failed: schema_invalid - doc_type 'takeaway_menu_-_mango_tree_thai_(syn)' not in vocabulary
- `reg-doc51_other_junk` [junk] failed: schema_invalid - doc_type 'hi,_are_we_still_on_for_thursday?_thanks,_sam_(synthetic_message)' not in vocabulary
- `reg-doc52_other_junk` [junk] failed: schema_invalid - doc_type 'holiday_booking_confirmation_-_costa_del_sol_(syn)' not in vocabulary
- `reg-doc53_other_junk` [junk] failed: schema_invalid - doc_type 'gym_membership_reminder_(syn)_-_personal' not in vocabulary

## Field errors (22 raw; first 40, all are in report.json) Ids marked **[excluded]** count in the raw view only.

- `reg-doc09_sales_invoice_british_text_date` **[excluded]** [british_text_date] date: missed, truth '2025-10-05', predicted None
- `reg-doc09_sales_invoice_british_text_date` **[excluded]** [british_text_date] total: missed, truth 3136.52, predicted None
- `reg-doc10_purchase_invoice_british_text_date` [british_text_date] date: missed, truth '2025-10-19', predicted None
- `reg-doc10_purchase_invoice_british_text_date` [british_text_date] total: missed, truth 3198.91, predicted None
- `reg-doc11_purchase_receipt_british_text_date` [british_text_date] date: missed, truth '2026-03-02', predicted None
- `reg-doc11_purchase_receipt_british_text_date` [british_text_date] total: missed, truth 281.17, predicted None
- `reg-doc12_sales_invoice_british_text_date` **[excluded]** [british_text_date] date: missed, truth '2025-05-25', predicted None
- `reg-doc12_sales_invoice_british_text_date` **[excluded]** [british_text_date] total: missed, truth 1801.54, predicted None
- `reg-doc13_purchase_invoice_british_text_date` [british_text_date] date: missed, truth '2025-09-04', predicted None
- `reg-doc13_purchase_invoice_british_text_date` [british_text_date] total: missed, truth 1485.54, predicted None
- `reg-doc14_purchase_receipt_british_text_date` [british_text_date] date: missed, truth '2026-01-30', predicted None
- `reg-doc14_purchase_receipt_british_text_date` [british_text_date] total: missed, truth 1016.44, predicted None
- `reg-doc15_sales_invoice_british_text_date` **[excluded]** [british_text_date] date: missed, truth '2025-10-15', predicted None
- `reg-doc15_sales_invoice_british_text_date` **[excluded]** [british_text_date] total: missed, truth 1188.79, predicted None
- `reg-doc16_sales_invoice_numeric_date` **[excluded]** [numeric_date] date: missed, truth '2025-05-26', predicted None
- `reg-doc17_purchase_invoice_numeric_date` [numeric_date] date: missed, truth '2025-06-08', predicted None
- `reg-doc18_purchase_receipt_numeric_date` [numeric_date] date: missed, truth '2025-12-17', predicted None
- `reg-doc19_sales_invoice_numeric_date` **[excluded]** [numeric_date] date: missed, truth '2025-08-20', predicted None
- `reg-doc20_purchase_invoice_numeric_date` [numeric_date] date: missed, truth '2025-12-28', predicted None
- `reg-doc21_purchase_receipt_numeric_date` [numeric_date] date: missed, truth '2026-01-29', predicted None
- `reg-doc22_sales_invoice_numeric_date` **[excluded]** [numeric_date] date: missed, truth '2025-05-05', predicted None
- `reg-doc25_purchase_receipt_ocr_noise` [ocr_noise] total: missed, truth 680.0, predicted None

## Issue errors (0 raw) Ids marked **[excluded]** count in the raw view only.

- none

## Limits of this report

- **Exclusion:** 19 documents are left out of the second view of every score (lists: `sales_invoice_issuer_v1` of 2026-12-09). The first view always includes them. Neither view alone is the whole picture.
- **Product limit (not a fixture issue):** The product has no issuer field, so it cannot distinguish a document the client issued from one addressed to the client. This holds whatever happens to the fixtures, and is the finding carried into v4.1.
- Synthetic documents with labels written by the generator; no person has independently checked them (see docs/EVAL_LABELLING.md). Not evidence about real client documents.
- One run, one prompt, one model setting. Intervals are Wilson 95% for a fixed sample, not a guarantee for new data.
- Cost is only as good as the prices supplied; none are assumed.
