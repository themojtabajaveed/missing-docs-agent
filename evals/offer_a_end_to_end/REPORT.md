# Offer A, end to end: documents in, clean data out, human review

Run on 22 Oct 2026 against `main` at `d4d6542` (no product code changed). Synthetic and public documents only. Nothing was approved, handed off or sent. No secrets were used or stored.
The model is `gemini-3.5-flash-lite` (prompt v3, schema 3), called through this sandbox's agent proxy, which adds the credential. The repo holds no key.

Every rate below has its numerator and denominator. Where a number could not be measured here, it says **UNVERIFIED** and why.

## What "end to end" means here

`run_pipeline.py` puts each document through the same path `scripts/demo.py` builds, with the real model in place of the loopback fake:

1. **Intake.** Staff upload API, then quarantine, then the intake worker: sandboxed content validation and release. The virus scanner is the test `FakeScanner` because ClamAV is not installed in this sandbox.
2. **Extraction.** The extraction worker runs the approved Gemini config and checks every value against the document's own text.
3. **Checklist matching.** The checklist engine runs the built-in `vat_quarterly` template.
4. **Review routing.** The review queue (`/review`). The checklist is read twice:
   - with the default policy, where a person accepts every document;
   - with the practice's automatic-acceptance policy on (throwaway database only).
5. **Chase draft.** One draft per job. Drafted only.

Jobs: the 126 dev_v1 documents are spread over the four VAT quarters of 2025-26 in manifest order (document *i* goes to quarter *i* mod 4). So most documents in each job are outside its quarter. That is how wrong-period handling is measured. Everything ran in a throwaway PostgreSQL 16 cluster, which was destroyed afterwards.

Scripts, in order:
1. `fetch_govuk.py`
2. `run_pipeline.py`
3. `score.py`
4. `shots.py`

Records are under `results/`:
- `pipeline.json` is every document's raw outcome.
- `summary.json` holds the numbers below.
- `evalkit_dev_v1__v3__offer_a_20261022/` is the like-for-like extraction re-run.

## Part 1a: the 126-document synthetic set, real product path, today

| Measure | Result |
|---|---|
| Documents in | **126** |
| Processed (released by intake and read by extraction) | **49** |
| Unsupported (refused by intake) | **76** |
| Failed | **1** (dev-053: three provider attempts, 502/503/timeout) |
| Reconciles to 126 | yes (49 + 76 + 1) |
| Expected-unsupported files refused | **10/10** |
| Expected-extractable files processed | **49/116 = 42.2%** |
| Why the other 67 extractable files were not processed | **66** are plain `.txt` files, which the real intake refuses (`unsupported_type`: it takes PDF, PNG, JPEG and CSV only). **1** is the failure above. |
| Extraction routing | `needs_review` **49/49**; `extracted` (every value checked) **0/49** |
| Fields extracted vs expected, on the 49 processed | 245 labelled values expected, **245** extracted, **244** correct, 1 wrong |
| Fields extracted vs expected, over all 116 extractable documents | **245/550** labelled values extracted, **244/550** correct |
| The one wrong value | dev-063 (scanned PDF): `addressed_to` read as "Marlowe Dev Trading (SYN)" instead of "(SYNTHETIC)". It was held for review; nothing accepted it. |
| All five fields correct | **48/49 = 98.0%** of processed |
| Auto-accepted, default policy | **0/49** (by design: a person accepts every document) |
| Routed to human review, default policy | **49/49** |
| Auto-accepted, automatic policy on | **3/49 = 6.1%** (dev-042, dev-049, dev-056) |
| Correct among those auto-accepted | **3/3** |
| Routed to human review, automatic policy on | **46/49 = 93.9%** |
| Silent errors (wrong value accepted without review) | **0/126** under either policy |
| Value checked as "verified" but wrong | **0** |
| Wrong-period: processed documents labelled outside their job's quarter | **35** |
| … flagged `outside_period` | **35/35** |
| … used as evidence | **0/35** |
| In-period documents wrongly flagged as outside | **0/14** |
| Wrong client (3 of 6 processed; the other 3 are `.txt`) | 0/3 accepted, 3/3 held for review. **0/3** were named "possible wrong client": the screen says "addressee not checked" (photos) or "client not checkable" (sales invoices). |
| Time per document, all 126 | min **0.27 s**, median **0.37 s**, max **351.7 s** (refusals take well under a second) |
| Time per document, the 49 processed | min **7.2 s**, median **25.3 s**, max **311.3 s** |

Notes on the time row:
- Times are measured wall clock: upload, then intake, then extraction, one document at a time.
- The long tail is provider retries. 62 worker outcomes were recorded for 50 released files. The provider returned many 502/503 responses today (see 1b).

Chase drafts:
- Jul-Sep: drafted. It asks for sales invoices and bank statements.
- Oct-Dec: drafted. It asks for purchase invoices and bank statements.
- Jan-Mar: drafted. It asks for bank statements.
- Each matches what was really absent in that quarter. The dev set has no bank statements.
- **Apr-Jun: no draft.** The API returned 409 `nothing_to_request`. The one failed extraction (dev-053) turned every item, bank statements included, to "unclear: documents could not be read", so nothing was chased. That is safe, because nothing is chased that may have arrived. But one unreadable file blocks the whole chase for that quarter. This is worth a product decision.

Categories:

| Category | n | Outcome |
|---|---|---|
| `clean`, `british_text`, `numeric_date`, `ambiguous_date`, `null_date`, `null_total`, `ocr_noise`, `junk` | 66 | All refused at intake: every one is a `.txt` file. |
| `unsupported` | 10 | 10/10 refused at intake. |
| `pdf_text` | 10 | 10 processed, 10 all fields correct. |
| `photo_png` | 10 | 10 processed, 10 all fields correct. |
| `photo_jpeg` | 10 | 10 processed, 10 all fields correct. |
| `pdf_scanned` | 8 | 8 processed, 7 all fields correct. |
| `pdf_multipage` | 6 | 5 processed, 1 failed (provider), 5 all fields correct. |
| `wrong_year` | 6 | 3 processed (all flagged), 3 refused (`.txt`). |
| `wrong_client` | 6 | 3 processed (all held for review), 3 refused (`.txt`). |

### 1b. Like-for-like re-run of the recorded extraction eval

`python -m evalkit run --schema v3`, the same command as the 12 Oct run, on the same 126 documents.

| | 12 Oct (prompt v2, M1) | 12 Oct (prompt v3, M4) | **Today (prompt v3)** |
|---|---|---|---|
| 126 = processed + failed + unsupported | 116 + 0 + 10 | 116 + 0 + 10 | **98 + 18 + 10** |
| All four fields correct, end to end | 106/116 | 106/116 (v1 labels); 108/116 rescored on v2 labels | **94/116 = 81.0%** |
| All four fields correct, of processed | 106/116 | 106/116 / 108/116 | **94/98 = 95.9%** |
| Auto-accepted | 90 | 12 | **11** |
| Sent to a person | 36 | 114 | **115** |
| Silent errors | **14** | **0** | **0** |
| Provider latency (p50, p95, max) | 1.3 s, 2.0 s, 2.3 s | 1.7 s, 3.1 s, 24.4 s | **24.7 s, 62.6 s, 62.7 s** |

- **What matches:** the 10 unsupported files are still refused for the expected reasons. Silent errors stay at 0, against 14 on the old v2 path. The review rate is about the same.
- **What differs:** 18 of 116 documents failed today with provider HTTP errors. Over 158 calls there were 60 server errors: 51 × 502 and 9 × 503. On 12 Oct there were none. So today's "processed 98" does **not** match the recorded 116. The cause is the provider, not the code: every failure is `http_error`, and the 98 that answered score 95.9% all-fields.
- **Which numbers to compare:** today's run is scored on manifest **v2** labels (the reviewer's 12 Oct correction). Compare it with the 108/116 rescore, not with 106/116.
- **Field errors on the 98:** 4 counterparty misreads on `ocr_noise` (`Ha1e`, `5YN`). All 4 were sent to a person, so none is silent.
- **Latency:** today's numbers include the agent proxy and repeated 502s. They are not comparable with 12 Oct.

**Key point:** the recorded "126 = 116 processed + 10 unsupported" is an *extraction-eval* number. The eval kit feeds `.txt` files straight to the model. The product's own intake refuses them, so **through the real product path the same 126 give 49 processed**. The 116 figure describes the extractor. It does not describe what a practice would see from these files.

### 1c. Product finding seen while taking the screenshots (not fixed here; product code untouched)

The queue's selected-job card shows the exception document's date next to the wrong file name.

- **Where:** `src/api/static/review/app.js:392`. `docName()` takes the first file name that appears in the item's explanation text, not the exception's own document.
- **Example:** in `shots/01_queue_flagged.png` the card shows **21 June 2025**, the date of `046_pdf_text.pdf`, which is the exception document per `/queue`. But it labels the source "082_photo_jpeg.jpg". In `02_queue_accepted.png` the same date is labelled "042_pdf_text.pdf".
- **Risk:** a reviewer could be pointed at the wrong file.
- **Also:** the card's "Reading the document's extracted values…" spinner was still showing after the network went idle. Cause **UNVERIFIED**.

## Part 1b: public gov.uk documents (out-of-scope stress test)

**What was fetchable** (`govuk_fetch.json`, 22 Oct 2026, network limited to www.gov.uk at the time):
- **9/15 URLs worked.** These were 8 HTML pages on www.gov.uk and 1 content-API JSON:
  - `/charge-reclaim-record-vat/keeping-vat-records`
  - `/paye-forms-p45-p60-p11d`
  - `/sa302-tax-calculation`
  - `/guidance/vat-guide-notice-700`
  - `/self-assessment-tax-returns`
  - the SA102, SA103S and VAT68 form publication pages
  - `/api/content/…/self-assessment-employment-sa102`
- **6 failed:**
  - 5 blank-form PDFs on `assets.publishing.service.gov.uk` (SA102, SA103S, SA105, P11D WS2, VAT68): the proxy refused the host with 403.
  - The same SA102 PDF path tried on www.gov.uk: HTTP 410.
- These are public guidance pages and blank forms. They are **not client documents**.

**What the product did:**

| | n | Result |
|---|---|---|
| Fetched files, as fetched | 9 | **9/9 refused at intake**: 8 HTML as `unsupported_type`, the JSON as `csv_invalid`. |
| Derived: each HTML page printed to PDF by headless Chromium from the fetched bytes (no network) | 8 | Labelled as derived, never counted as fetched. See the next three rows. |
| … refused | 1 | VAT Notice 700: `too_many_pages`. |
| … processed | 7 | **7/7 classified `other`**, state `extracted`. Values reported: "HM Revenue & Customs" as counterparty on 2, one date. |
| … used as evidence or auto-accepted | 0 | **0/7** under either policy. |

- The stress-test job's checklist shows every item missing.
- Its chase draft asks for sales invoices, purchase invoices and bank statements, which is correct for a client who sent none.
- Time per document: min 0.32 s, median 0.43 s, max 63.8 s (n = 17).
- Silent errors: **0/17**.

## Part 2: real public Companies House filed accounts

**Filed statutory accounts are not the same as a client's bank statements or invoices.** They are a different document type. The VAT pilot template has no item that accepts them, so this part tests reading and routing, not the VAT workflow.

**How the documents were fetched** (`fetch_companies_house.py`, 22 Oct 2026, after the network was opened):
- Public website only: `find-and-update.company-information.service.gov.uk` and the S3 host its own "View PDF" link redirects to.
- No API key, no account, no secret.
- One request at a time, at least 2 s apart, every redirect hop counted. **38 of the 40 allowed requests** were used.
- A plain identifying user agent.
- No block or challenge page was seen.
- `robots.txt` answered 404, so nothing is disallowed.
- Search: "bookkeeping". It returned 20 results; the active companies were taken in order.
- No company or person was contacted.
- PDFs stay in the sandbox. The only committed record is `results/companies_house_results.csv` (company number, accounts date, results).

**Why 12 companies, not about 25:** each company costs 3 requests (filing history, the 302, the PDF), plus 2 requests to start. That allows at most 12 companies within 40.

**A mistake on my side, stated plainly:**
- The site ignored `?category=accounts`, and the first version of the parser took the first filing with a PDF link. So **9 of the 12 downloads were not accounts**: incorporation documents, confirmation statements and a strike-off notice.
- They were **deleted unprocessed**.
- The parser now requires "accounts made up to". I re-parsed the saved filing-history pages offline, making no new requests.
- 3 of those 9 companies have accounts on file, but the request budget was spent, so they were not fetched.

| Measure | Result |
|---|---|
| Companies tried | **12** |
| PDFs fetched | 12 |
| … accounts PDFs kept | **3** |
| … non-accounts, discarded | 9 |
| Companies whose first filing-history page shows accounts | 6/12. The other 6 were incorporated in 2025–26 or have filed none yet. |
| Readable | **0/3 with a text layer**; **3/3 image-only** (`no_text_layer`) |
| Processed by the real intake path | **3/3** released (PDF, 3–8 pages) |
| Unsupported or rejected | **0/3** |
| Classified as | `prior_accounts` **3/3** |
| Flagged for review | **3/3** `needs_review`: image-only PDFs have no text to check against. All 3 were also flagged `currency_unknown` and `ambiguous_amount` on "total". |
| Used as evidence without a person | **0/3** |
| Wrong period: period end read vs the "made up to" date asked for | **3/3 match**, 0 mismatches. The product's own check flags nothing, by design: the `prior_year_accounts` item is `dated: not_checked`. The match was checked by `score_companies_house.py`, not by the engine. |
| Silent errors I can verify by reading the PDF myself | **0**. I read **3 of 3** PDFs page by page. Of 16 reported values, **16 correct**, 0 wrong, 1 missed: company name not reported on 07454404. Nothing was accepted without a person, so a silent error was not possible here. |
| Chase draft | 3/3 drafted, nothing sent. Each asks for bank statements, sales invoices and purchase documents for the year after the accounts. |
| Time per document | min **25.8 s**, median **25.9 s**, max **27.5 s** (n = 3, measured wall clock) |

Setup and other observations:
- **Job setup.** One fictional-address client and one `ltd_year_end` job per company.
  - `ltd_year_end` is a regression fixture, not supported for the pilot.
  - The job's period is the year *after* the filed accounts, so those accounts are exactly what its "prior year accounts" item asks for.
  - Only one fact was answered: "not the first period", which follows from the filing history. Loans, stock, employees and the rest were left unanswered, because nothing about these companies is invented.
- **Run-to-run variation.** The same 3 PDFs went through the path 3 times today. The first two runs were stopped by setup issues: no answered fact, then no contact email, which the API correctly refused. Every value reported was correct in every run. But *which* fields were reported changed between runs: a total was absent in runs 1–2 and present in run 3.
- **What "total" means here.** For accounts, "total" was read as net assets. That is correct against the page, but the field has no single meaning for this document type, which is why the product flagged it.
- **Too small to generalise.** Three PDFs, from one search term. **UNVERIFIED:** how the path behaves on text-layer accounts, paper-filed scans or larger companies.

## Screenshots (`shots/`)

1. `01_queue_flagged.png`: the review queue with the default policy. The Jul-Sep job is selected and flagged **Wrong period**, with each candidate document's problem listed.
2. `02_queue_accepted.png`: the same job after the admin turns the automatic policy back on, as when the auto-policy numbers were read. It reads **"Accepted so far: 042_pdf_text.pdf"** beside the flagged documents.
3. `03_evidence_flagged_wrong_period.png` (extra): the evidence review for one out-of-period document. It shows expected 1 Jul to 30 Sep 2025 and observed 21 June 2025.

## UNVERIFIED here

- **Virus scanning.** `FakeScanner` was used; ClamAV is not installed. M3 holds the ClamAV evidence.
- **Cost.** No prices were supplied, so no cost was computed.
- **Real client documents.** None were used. Nothing here measures them.
- **Repeatability.** One run per set. The provider's error rate today dominates the failures, so a re-run on a calmer day may give different processed counts.
- **The 66 refused `.txt` files.** It is unknown whether they would extract as well if they arrived as PDFs. That would need new files, and this eval invents none.

## How to re-run

```
python3.12 -m venv /tmp/venv && /tmp/venv/bin/pip install --require-hashes -r requirements-dev.lock
python evals/offer_a_end_to_end/fetch_govuk.py --out /tmp/govuk --render
GEMINI_API_KEY=... python evals/offer_a_end_to_end/run_pipeline.py --govuk-dir /tmp/govuk --out evals/offer_a_end_to_end/results/pipeline.json [--hold /tmp/stop]
GEMINI_API_KEY=... PYTHONPATH=src python -m evalkit run --dataset data/eval/manifests/dev_v1.json --provider gemini:gemini-3.5-flash-lite --confirm-synthetic --schema v3
python evals/offer_a_end_to_end/score.py
python evals/offer_a_end_to_end/shots.py --accepted dev-042      # while run_pipeline.py --hold is serving
# part 2 (records outside the repo; only the CSV is committed)
python evals/offer_a_end_to_end/fetch_companies_house.py --out /tmp/ch --record /tmp/ch_records/companies_house_fetch.json
GEMINI_API_KEY=... python evals/offer_a_end_to_end/run_companies_house.py --pdf-dir /tmp/ch --fetch-record /tmp/ch_records/companies_house_fetch.json --out /tmp/ch_records/companies_house_pipeline.json
python evals/offer_a_end_to_end/score_companies_house.py --work /tmp/ch_records --pdf-dir /tmp/ch   # needs a hand-check file in --work
```

Note on location: you asked for the update in `docs/eval/`. That folder does not exist, and the PR's scope is `evals/offer_a_end_to_end/` only, so both parts are in this one report.
