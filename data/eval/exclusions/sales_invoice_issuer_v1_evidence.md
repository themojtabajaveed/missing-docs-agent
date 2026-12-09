# Evidence for exclusion list `sales_invoice_issuer_v1`: where the existing labels disagree with what the documents say

Read-only audit of 9 Dec 2026, made before the exclusion list existed. It is the basis for `sales_invoice_issuer_v1.json` in this folder.

dev_v1 and regression_v1 as committed (both byte-identical to main). Read-only: no document, label, manifest or prompt was changed, and no model was called.
heldout_v1 was not opened. Every label was compared with what the document itself shows.

**Scope:** 116 dev + 53 regression extractable documents (10 of them junk); the 10 dev unsupported files carry no labels.

## Headline: all 61 sales invoices contradict themselves, and their labels take both sides

All **61** documents labelled `sales_invoice` (42 dev, 19 regression) have the same three features:
- they name a `Customer:`,
- they bill a *different* business on `Billed to:`, and
- they have no line naming who issued them.

On an invoice, the customer is the business billed, so these two lines contradict each other, and nothing on the page settles it.
- 57 bill the client itself (40 dev, 17 regression).
- 4 are the wrong_client documents, which bill another business (dev-105, dev-108, reg-doc44, reg-doc47).
- Formats: {'text': 39, 'text PDF': 7, 'scanned PDF': 3, 'image': 12}.

Each label agrees, as a string, with one printed line. But they don't agree with the same reading of the document:
- `doc_type = sales_invoice` (the client's own sale) follows the `Customer:` line: the client sold to that customer.
- `addressed_to = <client>` follows the `Billed to:` line: the client is the one being billed. A document billed to the client is, for the client, a bill to pay.
- So the two labels can't both be what the document plainly says. The document doesn't plainly support `sales_invoice` from the client's side.

The pattern comes from the generators. `scripts/generate_eval_sets.py` and `scripts/generate_evalset.py` print `Billed to:` from the `addressed_to` value, which is the client on every document type.

**For contrast:** all 98 purchase invoices and receipts (68 dev, 30 regression) are coherent. A `Supplier:` issued each one, it's billed to the client, and every label matches.

## The product has no issuer field

**The product has no issuer field. Because of that, it cannot tell a document the client issued apart from a document addressed to the client.** This finding stands whatever the owner rules on `addressed_to` and the fixtures. It is the one to carry into v4.1.

The evidence, all in committed code:
- **Extraction reports six fields:** `document_date, total, counterparty, addressed_to, period_start, period_end`.
  - See `src/extraction/prompt.py:10`. The database enforces the same list in `db/migrations/0007_extraction.up.sql:210`.
  - `counterparty` is "the other business named (supplier, customer, bank)". It says who the other party is, but not which way the document runs.
- **The checklist expects an issuer it never receives.** All three templates tie sales invoices to the client with `party: issuer`.
  - See `vat_quarterly.yaml:34`, `ltd_year_end.yaml:57` and `sole_trader_sa.yaml:52`.
  - The engine has nothing to check that against. It marks every sales invoice `client_not_checkable` for a person (`src/requirements/engine.py:131`: "the issuer is not extracted").
- **The eval's issue rule would flag a real sales invoice as wrong_client.** It flags `wrong_client` whenever `addressed_to` is not the client (`src/validate.py:8`).
  - A real sales invoice the client issued is addressed to its customer, so the rule would wrongly flag it.
  - The fixtures avoid this only because every sales invoice prints the client on `Billed to:`, which is the contradiction in the headline.
- **So "sales or purchase" rests on the printed title alone.** The prompt doesn't say whose side to classify from, and a title like "SALES INVOICE" is written from the issuer's side. A supplier's sales invoice sent to the client is a purchase for the client.

## Other disagreements

| split | doc | label | document shows | note |
|---|---|---|---|---|
| regression_v1 | reg-doc50_other_junk | `counterparty: null` | "Takeaway menu - **Mango Tree Thai** (SYN)" | Same pattern as the 12 Oct ruling on dev-111/dev-113 (a junk document that names a business). That ruling was applied to dev and heldout, but not to regression. |

## By design, listed but not counted as disagreements

- **12 OCR-damaged counterparty names.** dev-031, 032, 033, 034, 036, 038, 039, 040 and reg-doc23, doc26, doc29, doc33. The label is the clean name and the document prints a damaged one.
  - 11 record the printed form in `counterparty_printed`.
  - **reg-doc33 (an image) does not**, a small gap in the regression manifest.
- **7 ambiguous numeric dates.** dev-085 to dev-090 and reg-doc17. Each label uses the UK day/month reading, and all 7 are flagged `ambiguous_fields: [date]` / `needs_double_review`.

## No disagreement found

These all agree on every one of the 159 non-junk documents:
- document type vs printed title (with OCR damage like "5ALES INV0ICE" read as written)
- date
- total (and in every document that has line items, the line items add up to the printed total)
- `addressed_to` vs `Billed to:`
- VAT number present
- issue (wrong year / wrong client)

The junk documents' date, total and addressed_to are null, as they should be.

## The 61 sales invoices

| split | id | format | issue label | Customer (printed) | Billed to (printed) | issuer line | doc_type label | counterparty label | addressed_to label |
|---|---|---|---|---|---|---|---|---|---|
| dev_v1 | dev-001 | text | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-004 | text | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-007 | text | none | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-010 | text | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-013 | text | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-015 | text | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-018 | text | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-021 | text | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-023 | text | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-026 | text | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-029 | text | none | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-031 | text | none | Elmstead Care (5YN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-034 | text | none | Brook & Ha1e (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-037 | text | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-040 | text | none | Dunmore Lettings (5YN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-041 | text PDF | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-044 | text PDF | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-047 | text PDF | none | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-050 | text PDF | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-051 | text PDF | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-054 | text PDF | none | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-057 | scanned PDF | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-060 | scanned PDF | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-063 | scanned PDF | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-065 | image | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-068 | image | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-071 | image | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-074 | image | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-075 | image | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-078 | image | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-081 | image | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-084 | image | none | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Ashby Surveyors (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-085 | text | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-088 | text | none | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-091 | text | none | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-094 | text | none | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-095 | text | none | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-098 | text | none | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Cardew Dental (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-099 | text | wrong_year | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Elmstead Care (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-102 | text PDF | wrong_year | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) | none | sales_invoice | Brook & Hale (SYN) | Marlowe Dev Trading (SYNTHETIC) |
| dev_v1 | dev-105 | text | wrong_client | Dunmore Lettings (SYN) | Ridgeway Plumbing Ltd (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Ridgeway Plumbing Ltd (SYNTHETIC) |
| dev_v1 | dev-108 | image | wrong_client | Dunmore Lettings (SYN) | Ridgeway Plumbing Ltd (SYNTHETIC) | none | sales_invoice | Dunmore Lettings (SYN) | Ridgeway Plumbing Ltd (SYNTHETIC) |
| regression_v1 | reg-doc01_sales_invoice_clean | text | none | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc04_sales_invoice_clean | text | none | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc07_sales_invoice_clean | text | none | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc09_sales_invoice_british_text_date | text | none | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc12_sales_invoice_british_text_date | text | none | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc15_sales_invoice_british_text_date | text | none | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc16_sales_invoice_numeric_date | text | none | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc19_sales_invoice_numeric_date | text | none | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Foxley Homes (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc22_sales_invoice_numeric_date | text | none | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc23_sales_invoice_ocr_noise | text | none | Calder & Webb (5YN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Calder & Webb (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc26_sales_invoice_ocr_noise | text | none | Northgate Denta1 (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc29_sales_invoice_ocr_noise | text | none | Meridian Estates (5YN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc30_sales_invoice_clean_img | image | none | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc33_sales_invoice_ocr_noise_img | image | none | Ca1der & Webb (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Calder & Webb (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc36_sales_invoice_clean_img | image | none | Calder & Webb (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Calder & Webb (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc38_sales_invoice_clean | text | wrong_year | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc41_sales_invoice_clean | text | wrong_year | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) | none | sales_invoice | Meridian Estates (SYN) | Evalset Client (SYNTHETIC) |
| regression_v1 | reg-doc44_sales_invoice_clean | text | wrong_client | Northgate Dental (SYN) | Someone Else Ltd (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Someone Else Ltd (SYNTHETIC) |
| regression_v1 | reg-doc47_sales_invoice_clean | text | wrong_client | Northgate Dental (SYN) | Someone Else Ltd (SYNTHETIC) | none | sales_invoice | Northgate Dental (SYN) | Someone Else Ltd (SYNTHETIC) |

## Limits

- **Synthetic data only.** Labels were written by the generators (regression: legacy), and no person has independently reviewed them.
- **How images were read.** There is no OCR in this session. Images and scanned PDFs were read from a replay of the generators, which reproduces **all 179 files in both sets byte for byte** (126 dev, 53 regression). All 39 were also checked by eye, and every one is legible and matches.
- **Hand judgment on junk.** Whether a junk document names a business, a place or a person was decided by hand, using the 12 Oct reviewer rule.
- **The product has no issuer field,** so it cannot tell a document the client issued apart from one addressed to the client. This is separate from the fixture question and applies whatever the owner decides.
- **No model was run** for this report.
  - Gemini tier: **undetermined**. The key is injected by the proxy, and its project isn't visible from the session. Any run assumes the free tier.
- **Nothing was relabelled or edited.** heldout_v1 was not opened.
