# v4.1 measurement on dev_v1 (decision A), 9 Dec 2026

One live run, made once after the build was finished, at commit `d1df9b5` (clean tree). Prompt v4.1, schema 4, `gemini:gemini-3.5-flash-lite`,
7 s between calls. Manifest dev_v1 v3 (content `c41b0f64c7f8e3a3`), whose sales-invoice labels are **proposed and not approved**.

## Beside the October run (not compared)

Baseline: run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z` (prompt v3, the old fixtures). Its stored report says 106/116 on all four
fields under the labels of that day; under the current dev_v1 v2 labels it is 108/116.

| Measure | October v3 run, old fixtures (not compared) | v4.1 (this run, manifest `c41b0f64`) |
|---|---|---|
| Processed / failed / unsupported | 116 / 0 / 10 | 114 / 2 / 10 |
| Provider errors (separate from document errors) | 0 | 2: HTTP 503 on dev-028 and dev-061, each after its one retry |
| Document errors (a reply we could not use) | 0 | 0 |
| doc_type correct | 116/116 | 114/116 (114/114 processed) |
| All four fields, end to end | 108/116 = 93.1% on `d536dfea` (106/116 as stored, on `7a159017`) | **80/116 = 69.0%** on `c41b0f64` |
| counterparty | 106/116 on `7a159017`, 108/116 on `d536dfea` | **80/116** on `c41b0f64` (24 missed, 10 wrong) |
| date, total | 116/116 | 114/116 (the two provider failures) |
| issuer (extra field, not one of the four) | not measured | 103/110 labelled (5 wrong, 2 no prediction) |
| Silent errors | 0 | **2** (dev-017, dev-022) |
| Real problem called fine | 0/18 | 0/18 |
| False alarms | 0/98 | 0/96 |
| Review rate | 90.5% | 90.5% |
| Verified documents (state extracted) | 18/116 = 15.5% | 18/114 = 15.8% |
| Verified values | 243/434 = 56.0% | 297/511 = 58.1% |

## What went wrong: purchase counterparties left empty

On purchase documents the model now puts the supplier under `issuer` and leaves `counterparty` empty (23 missed, 6 wrong on purchases; 3 wrong on
sales). The v4.1 prompt defines counterparty as "the other business named" and issuer as "the business that issued the document"; the model reads
them as exclusive, although on a purchase they are the same business. Both silent errors are this: dev-017 and dev-022 had every value that was
present verified, so they were auto-accepted with counterparty missing. No threshold, guard or check was changed in response, and the prompt was
not re-tuned after this measurement: one measurement was asked for. A counterparty definition that says the supplier IS the counterparty on a
purchase is the obvious next step; it changes the prompt hash and needs its own approval and its own measurement.

## The direction rule on this run

It changed no type. All 108 invoices the model typed were typed correctly from the heading, and the derived direction agreed with that every time
it could be decided: 29 sales outgoing, 46 purchases incoming, 33 undetermined (pictures and scans: nothing on them is verified, so the heading stands).
So the doc_type score says nothing about the rule's value here; on these fixtures the heading was never wrong. What the rule buys is that a heading
which disagrees with the parties can no longer pass unnoticed, and that case does not occur in dev_v1.

## What this measurement does not prove

- That v4.1 is better or worse in general: one run, one model, synthetic documents, 116 scorable items.
- Anything against approved labels: the rewritten sales-invoice labels are a proposal awaiting the owner.
- A like-for-like comparison: the baseline ran prompt v3 on the old fixtures; 42 of the documents are different files now.
- Anything about heldout_v1, which was neither touched nor run, and still has the old sales-invoice layout.
- That the config can be used: nothing was approved. With prompt v4.1 the worker uses no model config until the owner approves one on a run.
- Provider tier: **undetermined.** The key is injected by the proxy and its project is not visible from the session. This note assumes the free
  tier and claims nothing else.

## Correction, 10 Dec 2026

The October column was headed as a baseline and set against this run's figures. It was scored on the old fixtures (manifest v1 `7a159017`, rescored on v2 `d536dfea`), where 42 of the 126 files are different documents, so it is not compared with this run. Each figure in the table now names its manifest. `c41b0f64`, `7ab78317` and `e9beb665` carry identical labels and files; only review records differ. The like-for-like baseline is prompt v3 on the rewritten files: 68/116 (`evals/m4/measurements.json`). No figure changed.

The heading below the table said "a prompt regression". On the same label values (label values `16023f2e`, shared by `c41b0f64` and `7ab78317`), prompt v3 (run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T082813Z`, files on branch `claude/compassionate-bohr-l8ziz5` at commit `13c7ca2`) has 5 counterparty errors on purchase documents and this run has 29, 23 of them left empty: the purchase failure is real. The overall figure is not a regression: 80/116 here against 68/116 for prompt v3 on the same label values.
