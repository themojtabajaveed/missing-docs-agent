# v4.2 measurement on dev_v1, 9 Dec 2026

One live run, made once after the v4.2 change, at commit `a5d3c22` (clean tree). Prompt v4.2 (system sha256 `5349643296fc…`), schema 4,
`gemini:gemini-3.5-flash-lite`, 7 s between calls, no retries needed. Manifest dev_v1 v3 (content `c41b0f64c7f8e3a3`), whose sales-invoice labels are
**proposed and not approved**. Rescores IDENTICAL.

v4.2 changes one thing against v4.1: the counterparty and issuer definitions in the prompt now say that on a purchase the supplier is both issuer
and counterparty, and that counterparty is never left empty because the name is already under issuer. No check, guard, threshold, label or scoring
rule changed.

| Measure | October v3 run, old fixtures, manifest `d536dfea` (not compared) | v4.1 (`…20261209T211520Z`, manifest `c41b0f64`) | v4.2 (this run, manifest `c41b0f64`) |
|---|---|---|---|
| Processed / failed / unsupported | 116 / 0 / 10 | 114 / 2 / 10 | 116 / 0 / 10 |
| Provider errors | 0 | 2 (HTTP 503) | 0 |
| Document errors | 0 | 0 | 0 |
| doc_type | 116/116 | 114/116 | 116/116 |
| **All four fields** | **108/116 = 93.1%** | **80/116 = 69.0%** | **96/116 = 82.8%** |
| counterparty | 108/116 | 80/116 | 96/116 |
| counterparty as printed | 114/116 | 86/116 | 104/116 |
| date / total | 116 / 116 | 114 / 114 | 116 / 116 |
| issuer (extra field) | n/a | 103/110 | 105/110 |
| Silent errors | 0 | 2 | **0** |
| Real problem called fine | 0/18 | 0/18 | 0/18 |
| False alarms | 0/98 | 0/96 | 0/98 |
| Review rate | 90.5% | 90.5% | 90.5% |
| Verified documents / values | 15.5% / 56.0% | 15.8% / 58.1% | 15.5% / 59.3% |

## The 20 counterparty errors left

- **Purchases: the stated cause is gone.** Counterparty missed on a purchase: 23 in v4.1, 0 here. The 5 purchase errors left are all OCR-damaged
  names copied as printed (`Ha1den Tools (SYN)` for `Halden Tools (SYN)`), the same kind of error the baseline makes.
- **Sales invoices: 13, 10 of them a new error.** On 9 sales-invoice pictures and scans (dev-057 scan; dev-065, 068, 071, 074 PNG; dev-075, 078,
  081, 084 JPEG) and on the wrong_client case dev-108, the model gives the issuer (the client, or for dev-108 the other business) as the counterparty
  instead of the customer billed. The other 3 sales errors (dev-031, 034, 040) are OCR copies. This error could not occur on the baseline's
  fixtures, which printed no issuer.
- **Junk: 2** (dev-111 null, dev-113 with its "(SYN)" tag), as in earlier runs.

## What this measurement does not prove

- Nothing against the October 108/116: that was manifest `d536dfea`, on the old fixtures, and is not compared with this 96/116 on `c41b0f64`. No further run was made (no v4.3, as instructed).
- It is not like-for-like: the baseline ran prompt v3 on the old fixtures, and 42 of the documents are different files now.
- One run, one model, synthetic data, 116 items. The direction rule again changed no type: the heading was right every time.
- Nothing is approved. The labels are proposals, and no config may run on v4.2 until the owner approves one.
- Nothing about heldout_v1, which was neither touched nor run.
- Provider tier: **undetermined.** The key is injected by the proxy and its project is not visible from the session. This note assumes the free
  tier and claims nothing else.

## Correction, 10 Dec 2026

The October column was headed as a baseline and set against this run's figures. It was scored on the old fixtures (manifest v1 `7a159017`, rescored on v2 `d536dfea`), where 42 of the 126 files are different documents, so it is not compared with this run. Each figure in the table now names its manifest. `c41b0f64`, `7ab78317` and `e9beb665` carry identical labels and files; only review records differ. The like-for-like baseline is prompt v3 on the rewritten files: 68/116 (`evals/m4/measurements.json`). No figure changed.
