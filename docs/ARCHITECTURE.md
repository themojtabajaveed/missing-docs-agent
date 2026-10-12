# Architecture

Reconciled with the code at M0 (base commit `3ca70a0`). Status labels follow `docs/STATUS.md`, which lists test IDs and known gaps for each row:
**[built]** = exists and has offline tests; **[scaffold]** = exists locally but is not a safe or complete implementation; **[planned]** = not in the repo.

This describes what the repo contains today. The target pilot architecture (API, worker, Postgres, private storage, authenticated UI) is proposed in `docs/DECISIONS.md` ADR-001. Since M2 the **identity, tenancy, storage-policy and audit foundation** of it is built (below, ADR-007); the worker, intake validation, UI and the product tables are not.

    Client upload (email / web form / shared folder)                      [planned]  src/intake/ is an empty placeholder
            |
      n8n intake workflow  --> file storage                               [scaffold] n8n/missing_docs_intake.json, never run in n8n,
            |                                                                         shell-injection risk (R6): do not import
      Extractor: provider adapters (Gemini, Groq, OpenAI-compatible)
        -> structured JSON + per-field confidence                         [built, mocked-provider tests; live runs recorded for Gemini only]
            |   no strict schema validation, no review state yet (R3)
            v
      Local JSON state: outputs/<client>.json, outbox/<client>.json       [scaffold]  git-ignored, overwritten per client
      Postgres (Supabase) schema draft + REST sync                        [scaffold]  db_schema.sql, src/db_sync.py; deployed state unknown
            |
      Checklist engine: rules/*.yaml + src/checklist/engine.py            [built]
            |
      Rule-based validator (wrong year / wrong client / not a business
      doc): src/validate.py                                               [built, used by the eval runner only; NOT in the pipeline (R1)]
            |
      Reconciler: invoices vs bank lines, duplicates                      [built as a module with 6 cases; NOT wired into the pipeline]
            |
      Chase drafter: deterministic templates from the missing-items list  [built]  no LLM in the draft path
            |
      Human approval gate (typed name; local outbox file)                 [scaffold] not authenticated; not bound to body/version (R5)
            |  approved
      Email send                                                          [planned]  chase.py has no send function by design
      Reminders at day 3 / 7 / 14                                         [partial]  due-date logic only; no scheduler process
            |
      Streamlit dashboard + audit of approvals                            [scaffold] local only; Reject records nothing (R20)

## Components

**Rules (`rules/`)** [built]. YAML per client type (sole trader SA, limited-company year end, quarterly VAT). Declarative so an accountant can read them. Each rule links to a public source. Not versioned; five rule doc_types cannot be produced by the extractor (R2).

**Checklist engine (`src/checklist/engine.py`)** [built]. Inputs: profile (type, flags, period) and classified documents. Output per rule: `complete | missing | unclear` plus detail. Handles monthly coverage by `YYYY-MM` label, conditional rules and the VAT-number check. It does not look at document dates against the period, and the declared `not_proforma` check is not enforced.

**Extractor (`src/extract/`)** [built, partly verified]. One prompt (v2) and a provider-agnostic layer with retry, failover and a circuit breaker, tested with fake providers. The only recorded live result is a 53-document synthetic run answered entirely by primary Gemini. Model output is parsed as JSON but not schema-validated. Providers are not allowlisted per data purpose (R13). The regex baseline is not AI and exists as a floor and an offline harness.

**Validator (`src/validate.py`)** [built, not wired]. Plain rules that flag wrong year, wrong client and non-business documents after extraction. The eval runner scores it; the pipeline does not use it.

**Reconciler (`src/reconcile/reconcile.py`)** [built, not wired]. Matches invoice totals/dates to bank lines and reports unmatched items and duplicates. Informational only. Uses binary floats for money (R15).

**Chase drafter and approval (`src/chase/chase.py`, `src/approve.py`)** [built / scaffold]. Drafts come from the structured missing-items list only; the template cannot invent requirements. Approval is a state machine in a local file; the approver is a typed name. The module has no send function.

**Scheduler** [partial]. `due_reminders()` computes which reminders are due and re-checks what is still missing. Nothing runs it.

**Audit** [scaffold]. Approval entries with timestamps in `outbox/<client>.json`; naive local time, overwritten per client (R12). The schema draft has an `audit_log` table that nothing populates beyond one sync row.

**Dashboard (`src/dashboard/app.py`)** [scaffold]. Streamlit; shows the checklist, the draft and the eval report. A local demo tool and not a security boundary.

**Identity, tenancy and audit foundation (`src/mdb/`, `src/api/`, `db/migrations/`)** [built, M2; throwaway-PostgreSQL tests; no identity provider or hosting chosen]. PostgreSQL schema `mda` with tenants, users, memberships (admin/reviewer/read_only, revocable), clients, jobs, storage-object metadata and an audit log that is append-only for runtime roles while its protective triggers are enabled (owner/superuser gap: R31); row-level security is forced on every table and driven by transaction-local identity settings written by the API (ADR-007, R26). FastAPI app (`src/api/app.py`) verifies RS256/ES256 JWTs, opens each request as `mda_authenticated` inside one tenant, and exposes tenant-scoped clients, jobs, search, CSV export, files, members and audit. Seven database roles, none privileged. Files sit behind an `ObjectStore` interface (local directory backend, R27). `make verify-m2` runs the proof. Not built: intake validation (M3), the worker, the UI, the product tables (checklist, extraction, chase) in the new schema (R19).

## Design decisions
1. **Rules decide, AI reads.** Compliance-adjacent output must be explainable. LLMs read documents and (optionally, later) polish drafts; they never decide what is required.
2. **Human approval before any send.** Protects the accountant's client relationships. The approval must become authenticated and bound to the exact message and checklist version (R5, R18).
3. **Declarative YAML rules.** Add a client type by adding a file.
4. **Synthetic data with ground truth.** Lets accuracy be measured honestly. Synthetic results are not real-client accuracy.
5. **Unclear is a first-class result.** Better to ask a human than to guess. Today `unclear` is produced only for a missing VAT number; extraction uncertainty, wrong period and wrong client should also route here (R1, R3).
6. **Evidence over labels.** Status claims in documents must point to code paths and test IDs (`docs/STATUS.md`, checked by `make verify-m0`).

## Out of scope
Tax advice, calculations, HMRC filing, real client data in this repo, payments, autonomous sending.

## Evaluation
Three frozen synthetic sets in `data/eval/` (regression 53, dev 126, held-out 248; manifests with per-file sha256, MIME, labels and review status) and `data/synthetic_clients/` (a 69-document clean baseline). The eval kit in `src/evalkit/` puts every document in exactly one of processed, failed or unsupported, reconciles to the manifest total, and recomputes scores from the raw per-document record. It reports per-field outcomes, issue-detection precision and recall, review rate, silent errors, latency and (given prices) cost. Decisions: `docs/DECISIONS.md` ADR-005 and ADR-006. Labels are generator-written and unreviewed (R23); no live model has been scored on the new sets. No missing-item precision/recall is reported yet (M5). The legacy runner `src/extract/run_eval.py` is deprecated (R9).
