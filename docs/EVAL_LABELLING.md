# Evaluation labelling guide

Applies to every manifest in `data/eval/manifests/` (regression_v1, dev_v1, heldout_v1). All documents are synthetic. Never add a real client document to any of them, and never show reviewers anything outside `data/eval/` and `data/evalset/`.

## Where labels stand today (read this first)

| Fact | State |
|---|---|
| Who wrote the labels | `scripts/generate_eval_sets.py` and `scripts/generate_evalset.py`: the labels are the values the generator put into each file ("by construction"). |
| Independently reviewed by a person | **No independent double review yet.** Every `review.status` is `generator_by_construction`, `legacy_by_construction`, `needs_visual_check` or `needs_double_review`, except three labels a reviewer corrected on 12 Oct (two in dev_v1, one in heldout_v1; `reviewer_corrected`, below). None is `double_reviewed`. |
| Who reviews | Founder reviews the queues; a sample is spot-checked by a second person (founder decision, 12 Oct). Not started. |
| Review queues | `data/eval/review/*_review_queue.csv` list every document a generator cannot vouch for: ambiguous dates (dd/mm vs mm/dd) and every photo or scanned page (legibility after blur and rotation was never checked by a person). All rows say `unreviewed`. |
| Consequence | The brief's release gate "independently labelled held-out set" is **not met**. Scores on these sets are engineering signals on synthetic text, not accuracy claims. |

## What each label means

| Field | Rule |
|---|---|
| `doc_type` | One of the extractor vocabulary in `src/extract/prompt.py`. Menus, personal messages, bookings and other non-business items are `other`. |
| `date` | The document's own date as `YYYY-MM-DD`. Numeric dates are read **UK day/month/year**. `null` when no date is printed or the field is blank/illegible. Do not infer a date from other content. |
| `total` | The number on the total line (`Total GBP`, `Amount due`, `Grand total`), in pounds, no currency symbol. `null` when no total is printed. **Do not add up line items to invent a total.** |
| `counterparty` | The other party: the supplier on purchase documents, the customer on sales invoices. Written the way the generator intended (`Name (SYN)`). |
| `counterparty_printed` | Only where the file prints the name differently (OCR-style damage such as `5YN` or `Denta1`). It is the secondary "as printed" truth. The primary truth stays the intended name. |
| `addressed_to` | The "Billed to" party. `null` for non-business items. |
| `issue` | `none`; `wrong_year` (date outside the manifest period); `wrong_client` (billed to someone other than the manifest client); `not_a_business_doc`. Exactly one value, first match wins in this order: not a business doc, wrong client, wrong year (same order as `src/validate.py`). |
| `vat_number_present` | `true` only if a VAT number is printed. |

A null label is a claim: "the file does not show this". A model that answers with a value for a null label has **hallucinated**, and the report counts it separately from a wrong value.

## Double-review protocol (to be run by people; not yet run)

1. Two reviewers each open only the file (never the manifest label, never the generator) and write their label for every queued row in `reviewer1_label` and `reviewer2_label` (JSON of the fields above).
2. Rows where both agree on every field become `agreed_label`, status `double_reviewed`.
3. Rows where they differ go to a third decision-maker (the founder or a practising accountant), who writes `agreed_label` and a one-line reason. Record the number of disagreements per field and report agreement alongside any score.
4. A reviewer who finds the file itself ambiguous marks the field `ambiguous`; the document stays in the set with `flags.ambiguous_fields`. **Founder rule (12 Oct 2026):** such a document is "unclear" (the same tri-state as the product) and must never be auto-completed. The scorer enforces it without changing any label: auto-accepting a flagged document counts as a silent error even if the model's reading matches the reference label; routing it to a person is the correct outcome.
5. Changing any label is a **new manifest version** of the same split (its `manifest_version` goes up and the old manifest is archived; see "Reviewed label corrections" below), a new hash in `data/eval/manifests/FROZEN.json` and a note in the milestone doc. Editing a frozen manifest in place is detected by `make eval-regression-offline` and `python -m evalkit check`.
6. Reviewers sign off in the PR description with their role (not their client names). Reviewer notes must not contain client identifiers.

## Reviewed label corrections

A label the generator wrote can be ruled wrong by a reviewer. That is a product decision about what the label means, never a way to lift a score, and it is recorded
four times over:

1. `LABEL_CORRECTIONS` in `scripts/generate_eval_sets.py`: the decision, who made it, why, and the run that raised it. Regenerating reproduces it; the files never change.
2. The manifest: `manifest_version` goes up, a `label_changes` entry lists each old and new value, and each document gets `review.status = reviewer_corrected`
   with the previous value. `FROZEN.json` is updated in the same commit.
3. The previous manifest is archived byte for byte in `data/eval/manifests/history/<name>@<first 16 hex of its content hash>.json`. `evalkit rescore` scores a
   run against the manifest it was made on (the archive, when the current one differs), so every earlier run still rescores IDENTICALLY. A run whose
   manifest is neither current nor archived is refused, never scored against other labels.
4. The run that raised it gets an addendum scoring the same raw replies against the corrected labels, leaving its own report untouched.

| Date | Split | Documents | Change | Decided by |
|---|---|---|---|---|
| 12 Oct 2026 | dev_v1 (v1 to v2) | `dev-111` (pizza menu), `dev-113` (cinema tickets) | `counterparty` null to `Luigi's Corner`, `Odeon Riverside`. Counterparty is the other business named; these documents name one. They stay `other` / `not_a_business_doc`. The trailing "(SYN)" on junk lines tags the document, not the business, so it is not part of the name. | The reviewer, relayed by the founder, after run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z` (addendum `evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z/LABEL_CORRECTION.md`) |
| 12 Oct 2026 | heldout_v1 (v1 to v2) | `heldout-219` (kebab shop flyer) | `counterparty` null to `Anatolia Grill`, the same rule as dev_v1. Of the ten held-out junk documents it is the only one that names a business: `heldout-221` ("Holiday rental confirmation - Cornwall cottage") names a property, so it stays null. Made before any model has seen the held-out set. | The reviewer, relayed by the founder |
| PROPOSED 9 Dec 2026, **not approved** | dev_v1 (v2 to v3), regression_v1 (v1 to v2) | the 42 dev and 19 regression sales invoices (every `sales_invoice`), rewritten; an `issuer` label added to the 98 purchase documents | Each sales invoice used to print "Customer: X / Billed to: <client>" and name no issuer. It now prints its issuer on the Supplier line (the client; for a wrong_client case another business) and bills its customer; the Supplier line is never the Billed to business. Labels follow the document: `addressed_to` becomes the customer, `issuer` is added; doc_type, date, total, counterparty and issue are unchanged. Each rewritten document has review status `awaiting_owner_approval`. heldout_v1 is untouched. | Proposed by the build session (decision A, v4.1). Awaiting the owner. Previous manifests archived in `data/eval/manifests/history/` |
| 10 Dec 2026 | dev_v1 (v3), regression_v1 (v2) | the 42 dev and 19 regression rewritten sales invoices (the 61 in `rewritten_documents`) | The proposal above is **approved for these 61 documents only**: their rewritten files and their `issuer` and `addressed_to` labels, and the FROZEN.json re-pin of dev_v1 and regression_v1. No label changes. Each leaves `awaiting_owner_approval` and returns to the review status it had underneath (a picture still needs its visual check, an ambiguous date its double review), with the proposal and the decision kept under `review.issuer_rewrite`; each `rewritten_documents` entry records `decided_by` and `decided_on`. `decided_by` names the owner by reference ("the owner (the operator named in src/public/business.py)"), because his name is written only there (`tests/test_public_legal.py`). Recording it changes the manifests' content hash, so FROZEN.json is re-pinned for those two sets and the pre-decision manifests are archived. The `issuer` labels added to the 98 purchase documents (`issuer_label_added`) were **not** part of this decision and still await the owner. heldout_v1 is untouched. | The owner (the operator named in src/public/business.py), on the recommendation of the assistant directing the v4 build. Pre-decision manifests archived (listed here, not compared) as `dev_v1@c41b0f64c7f8e3a3`, `regression_v1@bd8c9cc84502592f`; the first recording, which wrote his name into `decided_by`, as `dev_v1@7ab7831761d04d98` (the v4.3 run was made on it), `regression_v1@53a1c2043901dd76` |

**Who decided on 10 Dec 2026.** In dev_v1 and regression_v1, `decided_by: "the owner (the operator named in src/public/business.py)"` means the owner, the operator named in src/public/business.py. On 10 Dec 2026, on the recommendation of the assistant directing the v4 build, he approved: the rewritten files and the `issuer` and `addressed_to` labels of the 61 rewritten sales invoices (42 in dev_v1, 19 in regression_v1, the ids listed in `rewritten_documents`), and the FROZEN.json re-pin of dev_v1 and regression_v1. He did not approve the `issuer` labels added to the 98 purchase documents, which still await him. The manifests name him by reference because his name is kept out of project data files.

**Relocated archive (10 Dec 2026).** `regression_v1@53a1c2043901dd76.json`, the archive of the first approval recording for regression_v1, was moved byte for byte from `data/eval/manifests/history/` to `docs/manifest-history/`: no run was made on it, and the guard that keeps the owner's written name out of scanned project data (`tests/test_public_legal.py`) exempts `docs/`. Among the files that guard scans, his name is thereby confined to `src/public/business.py` and `data/eval/manifests/history/dev_v1@7ab7831761d04d98.json`, the exact manifest the v4.3 run was measured on (a different set from the regression_v1 archive above, not compared with it).

## Known limits of the sets

- One generator per split, shared templates across splits: a model that memorises the template looks better here than on real documents.
- Photo and scan degradation is mild (blur, small rotation, speckle). Real phone photos are worse.
- heldout_v1 still has the pre-v4.1 sales-invoice layout ("Customer: X / Billed to: <client>", no issuer): its sales invoices read as documents addressed to the client. Changing it is the owner's decision.
- UK-style names and amounts only; no credit notes, no multi-currency, no handwritten text.
- 20 held-out and 10 dev files are deliberately unsupported (empty, truncated, zip, encrypted PDF, 21-page PDF, random binary); they test refusal, not extraction.
