# Repository status (Milestone 0 audit, updated for Milestone 1)

Source of truth for what exists, what is tested and what is not. Written from the code and from runs, not from README labels.
Evidence of record is in `artifacts/milestones/M0/` (regenerate with `make verify-m0`) and `artifacts/milestones/M1/` plus `evals/m1/` (regenerate with `make verify-m1`; M1 changes are in sections 2 and 8). Everything here is synthetic-data prototype status; nothing is certified.

- Base commit audited: `3ca70a0` ("Render eval report HTML in dashboard"), branch `main`, 11 Oct 2026.
- Baseline environment: Python 3.12 (pinned in `.python-version`, hashed `requirements-dev.lock`), pytest 9.1.1.
- No provider keys, no network, no real client data were used.

## 1. Baseline results

| Check | Result | Evidence |
|---|---|---|
| Existing offline suite (35 tests, unchanged) | 35 passed, 0 failed, run in a throwaway copy with keys scrubbed and the network namespace isolated | `artifacts/milestones/M0/baseline_pytest.txt`, `artifacts/milestones/M0/baseline_junit.xml` |
| Known-gap tests added by M0 (7) | 7 expected failures (strict xfail), each tied to a risk | `tests/test_known_gaps.py`, `docs/RISK_REGISTER.md` |
| Baseline-runner failure-path tests added by M0 (13) | Pass. Each of the five baseline steps (including report generation) is forced to fail in turn and must turn the baseline red; a missing or stale junit file cannot pass | `tests/test_m0_audit.py` |
| Verifier negative check | Planted bad test ID, bad path, test-less `tested` row and failed baseline are all detected; `verify` exits 1 | `artifacts/milestones/M0/negative_check.json` |
| `make setup` on Python 3.12 from the hashed lock | Transcript saved, `pip check` clean | `artifacts/milestones/M0/setup_transcript.txt` |
| Engine CLI over 9 clients | Runs; output recorded. The gaps it prints are the ones asserted in `tests/test_engine.py` (the CLI reads `expected.json`, so this is a consistency check, not an independent one) | `artifacts/milestones/M0/baseline_engine_cli.txt` |
| Offline regex evals (clean 69 docs, evalset 53 docs) | Run. Clean 69/69. Evalset numbers differ from the committed report (see section 3) | `artifacts/milestones/M0/baseline_eval_drift.json` |
| Live provider runs | **Not run.** No keys. Groq/Gemini availability is unverified here | none |

Pre-existing issue found and left as-is: `tests/test_dashboard.py::test_dashboard_renders_and_approval_needs_name` asserts `outbox/vat02.json` does not exist, so it fails in any checkout where `src/approve.py` or the dashboard has approved `vat02` (reproduced). Tests also write into the repo's git-ignored `outputs/` directory. `make test-baseline` avoids both by running in a throwaway copy. See R21.

## 2. Gap matrix

Status vocabulary: `tested` = implemented and asserted by an offline test (IDs cited); `implemented` = code exists, no direct test of the claim; `planned` = not in the repo; `unknown` = cannot be established offline.
Mocked-provider tests prove control flow, not live behaviour.

| Component | Status | Paths | Test IDs | Notes |
|---|---|---|---|---|
| Checklist engine (complete/missing/unclear, monthly coverage, conditional rules) | tested | `src/checklist/engine.py` | `tests/test_engine.py::test_complete_clients`, `tests/test_engine.py::test_gaps_detected`, `tests/test_engine.py::test_loan_agreement_alone_not_enough` | Coverage is by `YYYY-MM` period label only; document dates are never checked against the job period (R1). `not_proforma` check is declared in YAML and not enforced (R10). Partial months and the 6 Apr tax-year boundary are not modelled (R11). |
| Rule files (sole trader SA, ltd year end, VAT quarterly) | tested | `rules/sole_trader_sa.yaml`, `rules/ltd_year_end.yaml`, `rules/vat_quarterly.yaml` | `tests/test_engine.py::test_gaps_detected` | Each rule cites a gov.uk source. Five rule doc_types cannot be produced by the extractor (R2). SA retention note is marked unverified in the file. Rules are not versioned. |
| Synthetic client packs and generator | tested | `scripts/generate_synthetic.py`, `data/synthetic_clients/` | `tests/test_engine.py::test_all_data_synthetic` | 9 clients. Generator determinism is claimed (seeded) but not asserted by a test. |
| Labelled hard eval set (53 docs) | tested | `data/evalset/labels.json`, `scripts/generate_evalset.py`, `data/eval/manifests/regression_v1.json` | `tests/test_evalset.py::test_labels_consistent`, `tests/test_evalkit_manifest.py::test_regression_labels_are_exactly_the_m0_labels` | 45 text + 8 PNG, 0 PDF. 4 junk docs have null field labels, so per-field denominators are 53/49/49/49. M1 froze it as the regression set with hashes, labels unchanged. |
| Rule-based issue validator (wrong year / client / not business) | tested | `src/validate.py` | `tests/test_evalset.py::test_validate_rules_on_ground_truth` | **Used by the eval runner only; the pipeline never calls it** (R1). |
| Extraction prompt and strict output handling | implemented | `src/extract/prompt.py`, `src/extract/providers.py` | | Prompt v2. Model JSON is parsed but not schema-validated; null or wrongly-typed fields crash downstream code (R3). No prompt-injection tests (R22). |
| Provider adapters (Gemini, Groq, OpenAI-compatible, regex baseline) | tested | `src/extract/providers.py` | `tests/test_fallback.py::test_transient_5xx_retries_once_then_succeeds`, `tests/test_chain.py::test_quota_classifier`, `tests/test_fallback.py::test_backup_uses_proven_default_model` | Mocked HTTP only. `groq_vision` and the OpenAI adapter have no tests. Gemini auto-selects a model on 404 (R8), and a test currently enshrines that: `tests/test_chain.py::test_gemini_auto_picks_first_available_model`. |
| Fallback chain, retry and circuit breaker | tested | `src/extract/providers.py` | `tests/test_chain.py::test_404_provider_is_switched_off_for_the_run`, `tests/test_chain.py::test_429_circuit_reopens_after_cooldown`, `tests/test_chain.py::test_success_resets_failure_count`, `tests/test_fallback.py::test_failover_text`, `tests/test_fallback.py::test_image_skips_text_only` | Fake providers only. No evidence the backup chain works in a real outage: the recorded live run was answered 53/53 by primary Gemini. No provider allowlist or per-job/tenant cost caps (R13). |
| Image input to the model | tested | `src/extract/providers.py`, `data/evalset/doc30_sales_invoice_clean_img.png` | `tests/test_image_input.py::test_gemini_sends_inline_image`, `tests/test_evalkit_metrics.py::test_exact_bytes_reach_the_adapter_for_text_png_jpeg_and_pdf` | Request shape and exact bytes. The M1 runner classifies by file content, not suffix, and records the sha256 and MIME actually sent per document. No live image scoring since M0. |
| PDF input to the model | tested | `src/extract/providers.py`, `data/eval/dev_v1/`, `data/eval/heldout_v1/` | `tests/test_evalkit_metrics.py::test_gemini_adapter_puts_the_pdf_and_png_bytes_on_the_wire`, `tests/test_evalkit_metrics.py::test_pdf_is_not_sent_to_a_provider_that_cannot_read_pdf`, `tests/test_provider_capabilities.py::test_chain_routes_pdf_only_to_pdf_capable_providers_and_names_skips` | M1 added 27 dev and 56 held-out PDFs (text-layer, multipage, scanned) and proves the exact bytes and `application/pdf` reach the Gemini request body (mocked HTTP). **No PDF has been scored by a live model.** Only Gemini is marked PDF-capable. |
| Legacy eval runner and report generator | implemented | `src/extract/run_eval.py`, `src/extract/make_report.py` | | Lossy accounting (R9). **Deprecated in M1.** Kept so the committed M0-era reports stay reproducible; it now prints a deprecation warning. New work uses the eval kit below. |
| Eval kit: manifests, pre-flight, strict schema, failure-accounted metrics, runner, rescoring, held-out ledger (M1) | tested | `src/evalkit/`, `scripts/generate_eval_sets.py`, `data/eval/manifests/`, `evals/m1/`, `scripts/m1_audit.py` | `tests/test_evalkit_metrics.py::test_hand_calculated_field_outcomes_and_accounting`, `tests/test_evalkit_metrics.py::test_hand_calculated_issue_confusion_precision_recall`, `tests/test_evalkit_metrics.py::test_hand_calculated_review_silent_errors_latency_cost`, `tests/test_evalkit_metrics.py::test_every_injected_fault_becomes_a_counted_failure_never_a_skip`, `tests/test_evalkit_metrics.py::test_unsupported_formats_are_refused_before_any_provider_call_with_the_planted_reason`, `tests/test_evalkit_metrics.py::test_reconciliation_catches_missing_duplicate_unknown_rows_and_wrong_bytes`, `tests/test_evalkit_metrics.py::test_oracle_scores_100_percent_only_if_every_byte_arrived`, `tests/test_evalkit_metrics.py::test_heldout_runs_need_final_and_are_ledgered_once`, `tests/test_evalkit_metrics.py::test_live_runs_need_confirmation_pinned_model_and_an_approved_provider`, `tests/test_evalkit_metrics.py::test_rescore_reproduces_the_report_and_detects_tampering`, `tests/test_evalkit_manifest.py::test_splits_are_disjoint_and_frozen`, `tests/test_evalkit_manifest.py::test_sizes_the_brief_requires`, `tests/test_evalkit_manifest.py::test_preflight_classifies_by_content_not_extension`, `tests/test_evalkit_manifest.py::test_generator_reproduces_labels_text_and_pdf_bytes` | Every document ends as processed, failed or unsupported and the totals reconcile to the manifest; failures count against end-to-end rates. Tested offline with fakes and hand-calculated matrices. **The live path has never been run** (no keys). Labels are generator-written and not independently reviewed (R23). |
| Recorded live eval, 53 docs, primary Gemini | unknown | `evals/report_evalset_text_gemini_v2.json`, `evals/REPORT.md` | | Reproducible only with a key. Numbers in section 3. Not a real-client result. |
| Pipeline (folder -> extraction -> checklist -> chase draft) | tested | `src/pipeline.py` | `tests/test_pipeline.py::test_pipeline_matches_ground_truth_checklist`, `tests/test_pipeline.py::test_chase_only_when_needed` | Tested only with the regex baseline provider on clean text. Crashes on null `doc_type` (R3). Writes `outputs/` into the checkout. |
| Chase drafting (deterministic templates) | tested | `src/chase/chase.py` | `tests/test_chase.py::test_draft_content_vat02`, `tests/test_chase.py::test_no_draft_when_complete` | No LLM involved. Every `unclear` item is phrased as a missing VAT number (R4). |
| Approval state machine | tested | `src/chase/chase.py`, `src/approve.py` | `tests/test_chase.py::test_approval_gate_and_reminders`, `tests/test_chase.py::test_no_send_function` | Approver is a typed name, not an authenticated identity. Approval is not bound to the body or checklist version (R5). State is a local JSON file, overwritten per client (R12). |
| Reminder due-date logic (3/7/14 days, recheck) | tested | `src/chase/chase.py` | `tests/test_chase.py::test_reminders_cancel_when_resolved`, `tests/test_chase.py::test_approval_gate_and_reminders` | Pure functions. Naive local timestamps, no timezone or business-day handling. |
| Durable scheduler and stop-on-arrival | planned | | | Nothing runs reminders; no process, queue or clock. |
| Streamlit dashboard | tested | `src/dashboard/app.py` | `tests/test_dashboard.py::test_dashboard_renders_and_approval_needs_name` | Local scaffold. The Reject button records nothing (R20). Renders report text with `unsafe_allow_html=True` (R7). That test is state-dependent (R21). |
| Duplicate detection | implemented | `src/pipeline.py`, `src/reconcile/reconcile.py` | | Pipeline: SHA-1 of whitespace-normalised text, text files only, so images and PDFs are never deduplicated (R14). Pipeline-level behaviour is not asserted directly. |
| Invoice-to-bank reconciliation | tested | `src/reconcile/reconcile.py`, `data/recon_cases/` | `tests/test_reconcile.py::test_all_cases_match_ground_truth`, `tests/test_reconcile.py::test_reasons` | README and brief call this planned; it exists with 6 cases but is **not wired into the pipeline**. Uses binary floats for money (R15). |
| Companies House lookup | tested | `src/companies_house/ch.py`, `tests/fixtures/ch_company_example.json` | `tests/test_companies_house.py::test_summary_and_auth_shape`, `tests/test_companies_house.py::test_errors`, `tests/test_companies_house.py::test_non_march_year_end_drives_checklist` | Fixture only; no live call has ever been made. Optional in the pipeline. |
| Supabase sync code and schema draft | tested | `src/db_sync.py`, `db_schema.sql`, `scripts/apply_schema.py` | `tests/test_db_sync.py::test_sync_uses_upserts_and_service_key_only_in_headers`, `tests/test_db_sync.py::test_schema_has_rls_and_idempotence` | Mock HTTP. No tenant column, deny-all RLS only, checklist history overwritten (R19). |
| Deployed database, RLS and storage | unknown | `db_schema.sql` | | A Supabase project is recorded context only. Nothing here proves a deployed schema or policies. |
| n8n intake workflow | implemented | `n8n/missing_docs_intake.json` | | Never run inside n8n. Shell-injection risk (R6). Do not import as-is. |
| Secure upload, storage, quarantine, malware scan | planned | | | `src/intake/` is an empty placeholder. |
| Authentication, roles, tenant isolation | planned | | | No auth code. |
| Live email dispatch and delivery reconciliation | planned | | | Absent by design: `chase.py` has no send function (`tests/test_chase.py::test_no_send_function`). |
| Backup/restore, observability, retention, runbooks | planned | | | Nothing exists. |
| Reproducible environment and M0 evidence tooling | tested | `Makefile`, `requirements-dev.lock`, `.python-version`, `scripts/m0_audit.py` | `tests/test_m0_audit.py::test_all_steps_green_is_ok`, `tests/test_m0_audit.py::test_any_single_failing_step_fails_the_baseline`, `tests/test_m0_audit.py::test_missing_junit_cannot_pass_even_if_every_exit_code_is_zero`, `tests/test_m0_audit.py::test_baseline_ok_truth_table` | Failure paths of the baseline runner are tested with a fake step runner; the audit and verify subcommands are exercised by `make verify-m0` and its negative check, not by unit tests. Lock was generated for Python 3.12. No CI yet (needs a workflow file and a runner decision). |

## 3. Evaluation truth

- **Recorded run**: `evals/report_evalset_text_gemini_v2.json`: provider `gemini`, model `gemini-3.5-flash-lite`, prompt v2, 53 attempted, 0 exceptions, 0 unsupported, answered 53/53 by primary Gemini, 0 failovers.
- **Exact denominators** (recomputed from `data/evalset/labels.json` by `scripts/m0_audit.py`): doc_type 53; date 49; total 49; counterparty 49. Recorded accuracies are consistent with whole-number counts: doc_type 53/53, date 49/49, total 49/49, counterparty 46/49 (93.9%; REPORT.md shows 94% rounded). The 3 misses are `5YN`/`Denta1` OCR-damage cases in `doc23`, `doc26`, `doc29`.
- **Issue detection** 100% means all 53 docs got the planted label; the issue labels are 37 none, 6 wrong_year, 6 wrong_client, 4 not_a_business_doc. Zero false-complete cases cannot be claimed: nothing in this set tests a pack-level completeness decision.
- **`evals/REPORT.md` has a `chain(gemini,gemini_backup,groq)` section with no raw JSON behind it.** `make_report.py` run over the committed JSON does not reproduce that section. Its numbers are identical to the single-Gemini JSON and it says "Answered by gemini: 53", so it adds no backup-chain evidence.
- **Image modality**: 8 of 53 files are PNG (`clean_img` 4, `ocr_noise_img` 4); 0 PDFs. File signatures match extensions. `load_input` sends image bytes for these regardless of `--inputs`, so the 4/4 results most plausibly came from images, but the report does not record per-document modality. A rerun with modality logging (M1) is needed before any new image claim.
- **Reproducibility drift**: the committed regex-baseline evalset report says doc_type 66%; current code gives 77.8%, because images are now skipped for text-only providers and no longer scored as wrong. The committed Groq report is the older schema: its 8 image docs were scored wrong (it answered `other` with empty fields, which is consistent with the model receiving no document) and it has no `not_evaluated` key. Both are recorded, not edited. Details: `artifacts/milestones/M0/baseline_eval_drift.json`, `artifacts/milestones/M0/audit.json`.
- **Scoring caveat confirmed in code**: field denominators increment only after a successful extraction, while category totals increment on exceptions; `docs` counts attempts including skipped images, so category totals can sum to fewer than `docs`. For the committed Gemini run there were no exceptions, so its headline numbers are not affected.
- The Groq 403 reported for a 10 Oct preflight is **unverified**: no keys here. `evals/evalset_chain_error_2026-10-10.txt` records a different failure (missing `GEMINI_API_KEY` in the task environment).

## 4. Stale or wrong documentation (reconciled in this PR)

- `docs/ARCHITECTURE.md` marked the extractor, reconciler, chase drafter, approval gate, audit and dashboard as planned although code exists, and named Claude/GPT as the extractor; it now follows the code.
- `README.md` called `src/extract`, `src/chase` and `src/dashboard` placeholders, listed one test file, described invoice-to-bank matching as planned, and ended with an uncaveated accuracy sentence; fixed.

## 5. M0 acceptance

| Criterion | State |
|---|---|
| Inspect tree, branch, commit, manifests, rules, provider loader, tests, raw eval JSON, schema | Done (this document, `artifacts/milestones/M0/audit.json`) |
| Existing offline tests run; failures recorded | Done: 35/35 pass; one fragility and the environment issues recorded |
| `make setup`, `make test-baseline`, `make verify-m0` exist and fail loudly | Done (`Makefile`). Any failing baseline step turns the baseline red (tested). `verify-m0` checks that this file cites real paths and test IDs, and its negative check proves it can fail |
| Clean checkout reproduces offline results with no network or secrets | Done on this host with the network namespace isolated; `network_isolated` is recorded in the baseline JSON |
| README and architecture reconciled | Done |
| STATUS, DECISIONS, RISK_REGISTER, PILOT_DISCOVERY | Done |
| Raw image/PDF files evaluated and exact denominators recovered | Done as far as the committed data allows; PDF path unevaluated; per-document modality log is an M1 item |
| Existing-tool comparison and interview guide prepared | Done in `docs/PILOT_DISCOVERY.md` (comparison text taken from the founder's brief, not re-verified) |
| Buyer interviews and pilot sponsor | **Pending, external.** 0 of 5 interviews, 0 sponsors. Demand is not validated. |

## 6. Next five tasks as of M0 (superseded by section 8)

1. M1 manifest and metrics: hashes/MIME/labels/periods for every eval file, a frozen copy of the 53-doc set, and a metrics module that reports attempted, processed, failed, unsupported and per-field denominators. Test: hand-calculated confusion matrices; fault injection (timeout, malformed JSON, unsupported format) must reconcile to the manifest total (`make eval-metrics-test`).
2. Fix R3 first as the safest small change: strict schema validation of model output with failure routed to a review state. Test: flip `tests/test_known_gaps.py::test_null_doc_type_does_not_crash_pipeline` to a normal test plus malformed-type cases.
3. Wire period/client validation into the pipeline so out-of-period or other-client documents can never complete a requirement (R1, R2). Test: flip `tests/test_known_gaps.py::test_out_of_period_documents_do_not_complete_requirements`; add the named false-complete safety suite.
4. Add modality and provider logging per document to eval reports; add a few synthetic PDFs (committed, with hashes). Test: the loader and reports show bytes and MIME actually sent.
5. Add CI that runs `make test-baseline` with mocked providers only (needs founder confirmation on the runner and workflow permissions).

## 7. Decisions needed

Nothing blocks tasks 1 to 4. Before M2 (persistent state): hosting region and database/auth provider; UI stack (see `docs/DECISIONS.md` ADR-001); paid model policy and cost cap. Before any real document: the founder and practice must approve the data-processing package. Do not send real documents through the free Gemini tier (its terms use free-tier inputs to improve products, per the brief's source; recheck before release).

## 8. Milestone 1 update (honest evaluation and failure accounting)

Evidence: `artifacts/milestones/M1/` (junit, regression, floor check, live-guard transcript), committed runs in `evals/m1/runs/`, held-out ledger `evals/m1/heldout_ledger.json`. Regenerate with `make verify-m1`. Summary and founder fact sheet: `docs/milestones/M1.md`.

| Criterion | State |
|---|---|
| Manifests with hashes, MIME, labels, periods; original 53 frozen as regression | Done: `data/eval/manifests/regression_v1.json`; `FROZEN.json` pins all three content hashes |
| Development set separate from a held-out release set of at least 200 documents | Done: dev 126 (116 extractable), held-out 248 (228 extractable); no shared id, file bytes or record (`tests/test_evalkit_manifest.py::test_splits_are_disjoint_and_frozen`) |
| Clean text, raw PDFs, phone-style photos, noisy/rotated/multipage, null and ambiguous fields, wrong client/year, unsupported files | Done: 16 categories in both sets (`tests/test_evalkit_manifest.py::test_required_input_variety_is_present`) |
| Reviewer labelling instructions; double review of ambiguous labels | Instructions and queues done (`docs/EVAL_LABELLING.md`). **Double review not done: nobody has reviewed anything.** Release gate "independently labelled" is not met (R23) |
| `make eval-regression-offline`, `make eval-metrics-test`, `make eval-live` | Done. `eval-live` refuses without CONFIRM_SYNTHETIC=1, a pinned approved model and a manifest; refusal paths are in `artifacts/milestones/M1/live_guard_transcript.txt` |
| Metrics verified on hand-calculated confusion matrices; faults injected | Done (tests above). Five planted metric bugs were each caught by the tests during development |
| Denominators and failure coverage reconcile to the manifest total; no silent skip | Done: reconciliation is part of every report and of `make verify-m1` |
| PDF and image bytes truly reach the adapter | Done for the adapter request (mocked HTTP) and the runner (sha256 and MIME recorded per document); oracle self-test proves every document arrives intact |
| Raw output and scoring code reproducible; thresholds chosen on dev only | Done: `python -m evalkit rescore` recomputes a report from `raw.jsonl`; threshold file and `--final` guard enforce dev-only tuning. The threshold is **unset** (provisional 0.6) |
| Live runs only on frozen manifests, only to committed locations | Done (founder review fix): a live provider is given a manifest only if it sits in `data/eval/manifests`, is listed in `FROZEN.json` with a matching content hash and every document path stays under `data/`; a manifest that merely says `synthetic: true` is refused before any credential is read. Live runs ignore `--out` and `--ledger`, so a held-out look always lands in the committed ledger (`tests/test_evalkit_metrics.py::test_live_check_accepts_only_frozen_manifests`, `tests/test_evalkit_metrics.py::test_cli_refuses_an_unfrozen_manifest_before_touching_any_provider`, `tests/test_evalkit_metrics.py::test_live_runs_ignore_out_dir_and_ledger_overrides`) |
| Ambiguous documents are "unclear" | Done (founder rule): documents flagged ambiguous in a manifest must never be auto-completed; auto-accepting one is counted as a silent error even if the value matches (`tests/test_evalkit_metrics.py::test_ambiguous_documents_are_unclear_and_never_auto_completed`). Latency, tokens and cost count one row per document id |
| Verifier has teeth | Done: `make negative-check-m1` corrupts a throwaway copy **seven** ways (edited raw row, edited frozen label, changed file bytes, edited frozen hash, modified legacy `evals/*.json`, deleted ledger entry, threshold chosen on held-out) and requires each to be detected; two controls (the untouched copy passes the manifest check and passes `verify`) make nine cases in all (`artifacts/milestones/M1/negative_check.json`) |
| Live score | **Not produced, by design and by lack of keys.** Only the regex baseline (not AI) and an oracle (harness test) have run |

Offline floor on the new sets (regex baseline, not AI; text-only so it cannot read images or PDFs): regression 35/53 processed (66.0%), dev 54/116 extractable processed (46.6%), held-out 103/228 (45.2%); all four fields correct end-to-end 37.7% / 4.3% / 4.8%. Those numbers exist to show the accounting works and that failures count; they say nothing about model accuracy.

## 9. Next five tasks after M1

1. **Approved by the founder (12 Oct), dev set only, never held-out.** With a pinned model ID and the key supplied by environment variable only: one live dev-set run, `make eval-live PROVIDER=gemini:<pinned-model-id> DATASET=data/eval/manifests/dev_v1.json CONFIRM_SYNTHETIC=1`, to produce the first honest model numbers (including per-document modality) and to choose the auto-accept threshold on dev. The held-out set stays untouched until prompts and thresholds are frozen.
2. Have two people review the queued labels (`data/eval/review/`) so the independent-labelling gate can be claimed.
3. Fix R3 and R22: strict schema validation exists in `src/evalkit/schema.py` for evaluation; move it into the pipeline with a review state, flip `tests/test_known_gaps.py::test_null_doc_type_does_not_crash_pipeline`.
4. Wire period/client validation into the pipeline (R1, R2) and flip the R1 test.
5. Add CI that runs `make verify-m1` with no keys (needs founder confirmation of the runner and workflow permissions).
