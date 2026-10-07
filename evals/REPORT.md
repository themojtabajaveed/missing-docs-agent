# Eval report

All documents are synthetic. 'Baseline' = a regex parser, not AI; it is the floor a real model must beat.

## clean set, inputs=text: regex_baseline [BASELINE (not AI)]
- model: n/a, prompt v2, 69 documents

| field | accuracy |
|---|---|
| doc_type | 100% |
| date | 100% |
| total | 100% |
| counterparty | 100% |

| category | all fields correct | docs |
|---|---|---|
| clean | 100% | 69/69 |

## evalset set, inputs=text: chain(gemini,gemini_backup,groq) [AI]
- model: n/a, prompt v2, 53 documents

| field | accuracy |
|---|---|
| doc_type | 100% |
| date | 100% |
| total | 100% |
| counterparty | 51% |

Issue detection (wrong year / wrong client / not a business doc): **100%**

| category | all fields correct | docs |
|---|---|---|
| british_text_date | 43% | 3/7 |
| clean | 55% | 11/20 |
| clean_img | 0% | 0/4 |
| junk | 100% | 4/4 |
| numeric_date | 57% | 4/7 |
| ocr_noise | 43% | 3/7 |
| ocr_noise_img | 0% | 0/4 |

Provider failovers during run: 82

<details><summary>28 errors / misses</summary>

- doc03_purchase_receipt_clean.txt: wrong ['counterparty']
- doc05_purchase_invoice_clean.txt: wrong ['counterparty']
- doc06_purchase_receipt_clean.txt: wrong ['counterparty']
- doc09_sales_invoice_british_text_date.txt: wrong ['counterparty']
- doc10_purchase_invoice_british_text_date.txt: wrong ['counterparty']
- doc11_purchase_receipt_british_text_date.txt: wrong ['counterparty']
- doc15_sales_invoice_british_text_date.txt: wrong ['counterparty']
- doc16_sales_invoice_numeric_date.txt: wrong ['counterparty']
- doc19_sales_invoice_numeric_date.txt: wrong ['counterparty']
- doc21_purchase_receipt_numeric_date.txt: wrong ['counterparty']
- doc23_sales_invoice_ocr_noise.txt: wrong ['counterparty']
- doc24_purchase_invoice_ocr_noise.txt: wrong ['counterparty']
- doc26_sales_invoice_ocr_noise.txt: wrong ['counterparty']
- doc29_sales_invoice_ocr_noise.txt: wrong ['counterparty']
- doc30_sales_invoice_clean_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc31_purchase_invoice_clean_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc32_purchase_receipt_ocr_noise_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc33_sales_invoice_ocr_noise_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc34_purchase_invoice_ocr_noise_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc35_purchase_receipt_ocr_noise_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc36_sales_invoice_clean_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc37_purchase_invoice_clean_img.png: RuntimeError: all providers failed: Client error '404 Not Found' for url 'https://generativelanguage.googleapis.com/v1beta/models/gemi
- doc38_sales_invoice_clean.txt: wrong ['counterparty']
- doc41_sales_invoice_clean.txt: wrong ['counterparty']
- doc43_purchase_receipt_clean.txt: wrong ['counterparty']
- doc44_sales_invoice_clean.txt: wrong ['counterparty']
- doc46_purchase_receipt_clean.txt: wrong ['counterparty']
- doc47_sales_invoice_clean.txt: wrong ['counterparty']

</details>

## evalset set, inputs=text: regex_baseline [BASELINE (not AI)]
- model: n/a, prompt v2, 53 documents

| field | accuracy |
|---|---|
| doc_type | 66% |
| date | 55% |
| total | 55% |
| counterparty | 74% |

Issue detection (wrong year / wrong client / not a business doc): **77%**

| category | all fields correct | docs |
|---|---|---|
| british_text_date | 0% | 0/7 |
| clean | 100% | 20/20 |
| clean_img | 0% | 0/4 |
| junk | 0% | 0/4 |
| numeric_date | 0% | 0/7 |
| ocr_noise | 0% | 0/7 |
| ocr_noise_img | 0% | 0/4 |

<details><summary>33 errors / misses</summary>

- doc09_sales_invoice_british_text_date.txt: wrong ['date', 'total']
- doc10_purchase_invoice_british_text_date.txt: wrong ['date', 'total']
- doc11_purchase_receipt_british_text_date.txt: wrong ['date', 'total']
- doc12_sales_invoice_british_text_date.txt: wrong ['date', 'total']
- doc13_purchase_invoice_british_text_date.txt: wrong ['date', 'total']
- doc14_purchase_receipt_british_text_date.txt: wrong ['date', 'total']
- doc15_sales_invoice_british_text_date.txt: wrong ['date', 'total']
- doc16_sales_invoice_numeric_date.txt: wrong ['date']
- doc17_purchase_invoice_numeric_date.txt: wrong ['date']
- doc18_purchase_receipt_numeric_date.txt: wrong ['date']
- doc19_sales_invoice_numeric_date.txt: wrong ['date']
- doc20_purchase_invoice_numeric_date.txt: wrong ['date']
- doc21_purchase_receipt_numeric_date.txt: wrong ['date']
- doc22_sales_invoice_numeric_date.txt: wrong ['date']
- doc23_sales_invoice_ocr_noise.txt: wrong ['doc_type', 'total', 'counterparty']
- doc24_purchase_invoice_ocr_noise.txt: wrong ['doc_type', 'total']
- doc25_purchase_receipt_ocr_noise.txt: wrong ['total']
- doc26_sales_invoice_ocr_noise.txt: wrong ['doc_type', 'total', 'counterparty']
- doc27_purchase_invoice_ocr_noise.txt: wrong ['doc_type', 'total', 'counterparty']
- doc28_purchase_receipt_ocr_noise.txt: wrong ['doc_type', 'total', 'counterparty']
- doc29_sales_invoice_ocr_noise.txt: wrong ['doc_type', 'total', 'counterparty']
- doc30_sales_invoice_clean_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc31_purchase_invoice_clean_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc32_purchase_receipt_ocr_noise_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc33_sales_invoice_ocr_noise_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc34_purchase_invoice_ocr_noise_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc35_purchase_receipt_ocr_noise_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc36_sales_invoice_clean_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc37_purchase_invoice_clean_img.png: wrong ['doc_type', 'date', 'total', 'counterparty']
- doc50_other_junk.txt: wrong ['doc_type']
- doc51_other_junk.txt: wrong ['doc_type']
- doc52_other_junk.txt: wrong ['doc_type']
- doc53_other_junk.txt: wrong ['doc_type']

</details>
