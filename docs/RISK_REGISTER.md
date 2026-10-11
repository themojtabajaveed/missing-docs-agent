# Risk register

Opened at M0 from the repository audit. Severity is for a supervised pilot with real client documents, not for today's synthetic-only prototype.
"Evidence" is a test ID, a file path or a reproducible command. R1 to R7 each have a strict-xfail test in `tests/test_known_gaps.py`: fixing one turns its test red until the marker is removed, so the register and the code cannot drift apart silently.
Items with no test are recorded from code inspection and should get a failing regression test before they are fixed.

## Safety and correctness

| ID | Risk | Severity | Evidence | Fix milestone | Status |
|---|---|---|---|---|---|
| R1 | **False complete.** The pipeline never applies period or client validation, so documents dated outside the job period (or addressed to someone else) satisfy requirements. `validate.issues()` runs only inside the eval runner. | Critical | `tests/test_known_gaps.py::test_out_of_period_documents_do_not_complete_requirements` | M4/M5 | Open |
| R2 | **Unsatisfiable rules.** Five rule doc_types (`asset_invoice`, `directors_loan_record`, `debtors_creditors_list`, `vat_return`, `takings_record`) are outside the extractor vocabulary, so those requirements can never become complete from real extraction. They would be chased forever. | High | `tests/test_known_gaps.py::test_every_rule_doc_type_is_extractable`, `artifacts/milestones/M0/audit.json` | M4/M5 | Open |
| R3 | **Unvalidated model output.** A reply with `doc_type: null` (or wrong types) raises in the pipeline and aborts the whole client run; there is no review state for unreadable files. | High | `tests/test_known_gaps.py::test_null_doc_type_does_not_crash_pipeline` | M4 | Open |
| R4 | **Wrong chase wording.** Every `unclear` item is phrased as an unreadable VAT number, including bank statements. A client could be told something false. | Medium | `tests/test_known_gaps.py::test_unclear_wording_is_specific_to_the_rule` | M5/M6 | Open |
| R5 | **Approval not bound to content.** An approved draft can be mutated afterwards and remains approved; no body hash, recipient, draft version or checklist version is recorded. | High | `tests/test_known_gaps.py::test_editing_an_approved_draft_invalidates_or_is_refused` | M6 | Open |
| R10 | **VAT framing too strong.** Rule text, comments and README say VAT "cannot be reclaimed" on an invoice without a VAT number. A missing number should be an informational review flag, not a tax conclusion. `not_proforma` is declared in the YAML and never enforced. | Medium | `rules/vat_quarterly.yaml`, `src/checklist/engine.py` | M5 | Open |
| R11 | **Period model too coarse.** Coverage is by `YYYY-MM` labels. No 6 Apr to 5 Apr boundary, partial months, statements spanning months, overlapping or amended documents. | High | `src/checklist/engine.py` (`month_list`) | M5 | Open |
| R14 | **Duplicate detection is text-only.** SHA-1 over whitespace-normalised text of text files; images and PDFs are never deduplicated; no per-tenant scoping. | Medium | `src/pipeline.py` | M3/M5 | Open |
| R15 | **Binary floats for money** in reconciliation and extraction scoring (`float`, tolerance of half a penny). | Medium | `src/reconcile/reconcile.py` | M1/M5 | Open |
| R22 | **Prompt injection untested.** The system prompt says to ignore instructions in documents, but no test feeds hostile text, and output is not schema-validated. | High | `src/extract/prompt.py` | M4 | Open |

## Security and data handling

| ID | Risk | Severity | Evidence | Fix milestone | Status |
|---|---|---|---|---|---|
| R6 | **n8n shell injection and unauthenticated approver.** Webhook `client_dir` and the query-string `user` are interpolated into shell commands; any caller who can reach the webhook controls the command and the approver name. Never run inside n8n; **do not import this workflow**. | Critical | `tests/test_known_gaps.py::test_n8n_commands_do_not_interpolate_request_fields` | Replace in M3/M8; n8n only as an optional adapter | Open |
| R7 | **Dashboard renders untrusted text as HTML** (`unsafe_allow_html=True` on report content that includes model output and filenames). | High | `tests/test_known_gaps.py::test_dashboard_does_not_render_untrusted_text_as_html` | M6 | Open |
| R13 | **Provider policy not enforced.** The documented chain `gemini,gemini_backup,groq` sends the same document to two vendors (Google, via two accounts, then Groq) with no allowlist, region, contract or per-job/tenant cost cap. The brief says free-tier Gemini use is for synthetic data only, and fallback is not permission to use a different vendor. A real document must not go through this chain. | Critical (for real data) | `src/extract/providers.py` (`get_chain`), `n8n/missing_docs_intake.json` | M4/M9, gate before M10 | Open |
| R18 | **No authentication.** Approver identity is typed free text in the dashboard and CLI; Streamlit is not a security boundary. | Critical (for real data) | `src/dashboard/app.py`, `src/approve.py` | M2/M6 | Open |
| R19 | **Database design is a draft.** No tenant column, deny-all RLS with no policies, a unique index that overwrites checklist history, and no evidence of what is deployed. | High | `db_schema.sql`, `tests/test_db_sync.py::test_schema_has_rls_and_idempotence` | M2 | Open |
| R12 | **Weak audit trail.** Timestamps are naive local time; the outbox file is overwritten per client so history is lost; only approvals are logged. | Medium | `src/chase/chase.py`, `src/approve.py` | M2/M6 | Open |
| R20 | **Dashboard Reject does nothing.** It shows a message and records no decision or audit entry. | Medium | `src/dashboard/app.py` | M6 | Open |

## Evaluation and reproducibility

| ID | Risk | Severity | Evidence | Fix milestone | Status |
|---|---|---|---|---|---|
| R8 | **Silent model swap.** `Gemini` with no model resolves to a different model on 404 via the `PREFER` list, and swallows discovery errors. Pinned model IDs are the stated policy. An existing test asserts the swapping behaviour, so it must be changed together with the fix. | Medium | `src/extract/providers.py`, `tests/test_chain.py::test_gemini_auto_picks_first_available_model` | M4 | Open |
| R9 | **Eval accounting is lossy** in the legacy runner: scoring outside the `try`, denominators count only successes, skipped images count in `docs` but not categories. **Mitigated in M1:** the new eval kit puts every document in processed, failed or unsupported, reconciles to the manifest total and counts failures against end-to-end rates. The legacy runner still exists, is marked deprecated and prints a warning. | High | `src/extract/run_eval.py`, `tests/test_evalkit_metrics.py::test_every_injected_fault_becomes_a_counted_failure_never_a_skip`, `tests/test_evalkit_metrics.py::test_reconciliation_catches_missing_duplicate_unknown_rows_and_wrong_bytes` | M1 | Mitigated |
| R16 | **Evidence does not reproduce.** `REPORT.md` has a chain section with no raw JSON; committed regex and Groq reports predate the current scorer; dependencies were unpinned; no CI. Partly mitigated by M0 (hashed lockfile, `make verify-m0`, drift recorded) and M1 (reports are regenerated from `raw.jsonl` by `python -m evalkit rescore`; committed runs are re-executed by `make floor-check-m1`). Still open: the old `REPORT.md` chain section, and no CI. | Medium | `artifacts/milestones/M0/baseline_eval_drift.json`, `artifacts/milestones/M1/floor_check.json` | M1 (partial), CI | Mitigating |
| R21 | **Tests are state-dependent and write into the checkout.** `tests/test_dashboard.py` fails once `vat02` has been approved in the same checkout (reproduced); `outputs/` is written by several tests. `make test-baseline` isolates this by running in a throwaway copy. | Low | `tests/test_dashboard.py::test_dashboard_renders_and_approval_needs_name` | M1 (fixture) | Mitigating |

| R23 | **Labels are not independently reviewed.** All labels are written by the generators; photo/scan legibility and ambiguous dd/mm dates were never checked by a person (`review_queue.csv` rows are all `unreviewed`). The brief's "independently labelled" release gate is not met, and a single synthetic generator per split shares templates, so scores will flatter any model that learns them. | High | `docs/EVAL_LABELLING.md`, `data/eval/review/*_review_queue.csv`, `tests/test_evalkit_manifest.py::test_ambiguous_and_unverified_labels_are_queued_not_claimed_as_reviewed` | M1 follow-up (people needed) | Open |
| R24 | **Held-out set can be burned.** Live runs now accept only frozen manifests and ignore `--out`/`--ledger`, so the ledger cannot be bypassed from the CLI or the runner. The ledger (`evals/m1/heldout_ledger.json`) refuses a second live scoring without a recorded reason, but it is a committed file, not a lock; anyone can edit it or tune on dev results from the same templates. No live model has been scored yet, so no threshold or model claim exists. | Medium | `tests/test_evalkit_metrics.py::test_heldout_runs_need_final_and_are_ledgered_once` | M1 | Mitigating |
| R25 | **Evaluation pre-flight is not intake security.** `src/evalkit/inputs.py` decides what the evaluator may send to a model (type by content, size, page count, encryption). It does not scan for malware, isolate parsers or quarantine; limits (20 MB, 20 pages) are proposals from the brief. One real gap was found and fixed in M1: a GIF header is valid UTF-8 and was classified as text until control bytes were rejected. | High (for real uploads) | `tests/test_evalkit_manifest.py::test_preflight_classifies_by_content_not_extension` | M3 | Open |

## Business

| ID | Risk | Severity | Evidence | Owner | Status |
|---|---|---|---|---|---|
| R17 | **Demand and differentiation unproven.** No interviews, no sponsor. Several incumbents already do request collection and reminders, and at least one advertises AI checks of uploads against the request, period and client (see `docs/PILOT_DISCOVERY.md`; vendor claims, not hands-on tested). The wedge may not be unique. | High | `docs/PILOT_DISCOVERY.md` | Founder (discovery gate) | Open |
