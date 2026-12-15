# Missing-Docs Agent

An AI agent for small UK accountancy practices. It works out which documents a client has **not** sent for their bookkeeping or tax job, then drafts a specific, polite chase email that a human approves before anything is sent.

> **Status: build-in-public, working prototype.** Rules, synthetic test data, the checklist engine, LLM extraction with provider fallback, chase drafting with human approval, a dashboard scaffold and a one-off 53-document synthetic eval all exist. The status column below is a summary; `docs/STATUS.md` has the evidence and the gaps.
>
> **All data in this repo is synthetic.** No real client data. The tool gives no tax advice and files nothing with HMRC.
>
> What exists, what is tested and what is not: see [`docs/STATUS.md`](docs/STATUS.md) (gap matrix with test IDs), [`docs/RISK_REGISTER.md`](docs/RISK_REGISTER.md) and [`docs/DECISIONS.md`](docs/DECISIONS.md). The status column below is a summary; those files win if they disagree.

## Why this exists
Chasing clients for bank statements, receipts and P60s is a recurring time sink for small practices (how much time is not measured in this repo). Several existing products already handle document requests and reminders. This project is a prototype of a narrower, supervised version: check what arrived, show why it may be wrong, draft a precise chase that a person approves, and measure how well each step works on synthetic data. It makes no claim to be better than existing tools; see `docs/PILOT_DISCOVERY.md`.

## What it does

| # | Step | Status |
|---|------|--------|
| 1 | Intake client uploads (PDF, photo, CSV) | planned |
| 2 | Classify + extract fields (type, date, amount, supplier, period) with confidence | **built; one recorded live run on 53 synthetic docs, answered entirely by primary Gemini: doc_type/date/total 53/53 and 49/49, counterparty 46/49 (93.9%). Synthetic, single run, not a real-client result.** |
| 3 | **Checklist engine**: compare what arrived with what that client type needs | **built** |
| 4 | Light reconciliation: invoice vs bank line, duplicates | **modules built and tested on 6 synthetic cases (`src/reconcile/`); not wired into the pipeline.** Pipeline duplicate detection covers text files only |
| 5 | Draft chase email, human approves, reminders at 3/7/14 days | **drafting, approval state machine and reminder due-date logic built (never sends). Approver is a typed name, not an authenticated identity; no scheduler runs the reminders** |
| 6 | Dashboard + audit log | **Streamlit board built (local scaffold); audit entries per approval in a local file; database not wired** |
| 7 | Eval: labelled docs, accuracy report | **built (M1)** - failure-accounted eval kit with frozen regression, dev and held-out sets (`docs/milestones/M1.md`); the only live model result so far is the single 53-doc primary-Gemini run in `evals/REPORT.md` |

## Repo map
    rules/                       checklist rules per client type (YAML), each cites a gov.uk source
    data/synthetic_clients/      9 fictional clients: documents + profile.json + expected.json
    scripts/generate_synthetic.py  regenerates the synthetic pack (seeded, deterministic)
    src/checklist/engine.py      the rules engine (works today)
    src/extract/                 provider-agnostic LLM extraction (Gemini/Groq/OpenAI via env keys), prompt, eval runner
    scripts/render_messy.py      renders synthetic docs to PDF and photo-like PNG (rotated, blurred, noisy)  (output data/rendered/ is git-ignored; run it to regenerate)
    db_schema.sql                legacy Postgres/Supabase schema draft (superseded by db/migrations; do not deploy)
    db/migrations/               M2: plain-SQL up/down migrations (tenants, memberships, clients, jobs, storage, audit) with forced row-level security
    src/mdb/, src/api/           M2: migration runner, role provisioning, seeds, object store; FastAPI app with JWT verification and tenant-scoped endpoints
    src/pipeline.py, approve.py, validate.py, db_sync.py   pipeline, human approval step, rule-based issue checks, Supabase sync
    src/chase|reconcile|dashboard|companies_house/          chase drafting + approval, invoice-to-bank matching, Streamlit board, Companies House lookup
    src/intake/                  empty placeholder (no upload handling yet)
    tests/                       35 original offline tests, tests/test_known_gaps.py (6 strict expected failures for confirmed defects), tests/test_m0_audit.py (failure paths of the baseline runner)
    n8n/                         intake workflow draft (never run in n8n; do not import: see docs/RISK_REGISTER.md R6)
    evals/                       committed eval reports (raw JSON + REPORT.md)
    docs/                        STATUS, ARCHITECTURE, DECISIONS, RISK_REGISTER, PILOT_DISCOVERY
    Makefile, scripts/m0_audit.py   reproducible setup, baseline run and verification (artifacts/milestones/M0/)

## How the rules engine works
Rules live in `rules/*.yaml`, one file per client type:
- `sole_trader_sa` - sole trader, Self Assessment
- `ltd_year_end` - limited company, year-end accounts
- `vat_quarterly` - VAT-registered business, quarterly return pack

Each file has:
- `sources`: the gov.uk pages the rules come from
- `required`: items every client of this type must provide
- `conditional`: items needed only when a flag in the client profile is true (e.g. `has_employees: true` requires a payroll summary; `is_cis_subcontractor: true` requires CIS statements)

Each rule names acceptable `doc_types`, a `severity` (blocker/warning), and optionally:
- `coverage: monthly` - one bank statement for every month of the period; the engine reports exactly which months are missing
- `checks` - extra review flags, e.g. a purchase invoice with no visible VAT number is returned as **unclear** so a person looks at it. This is an informational review flag, not a conclusion about whether VAT can be reclaimed; that is the practitioner's decision. (The `not_proforma` check named in the VAT rules file is declared but not yet enforced: `docs/RISK_REGISTER.md` R10.)

The engine (`src/checklist/engine.py`) takes a client profile and a list of classified documents and returns, per rule, one of `complete`, `missing` or `unclear`, with a detail string and the rule's source. It is deliberately **plain Python with no AI**: the AI reads documents, but rules decide what is missing, so every result can be explained and audited.

## How the synthetic data works
`scripts/generate_synthetic.py` (fixed random seed) creates 9 fictional clients, 3 per type, in `data/synthetic_clients/<id>/`:
- `bank_YYYY-MM.csv`, `sales_invoice_NN.txt`, `purchase_receipt_NN.txt`, etc.
- `profile.json` - client type and flags that trigger conditional rules
- `expected.json` - **ground truth**: which documents are present and which are deliberately missing

Three clients are complete; six have planned gaps: missing months of bank statements, a missing P60, missing CIS statements, missing payroll and stocktake, a missing director's loan record, a missing credit note, one purchase invoice with no VAT number, and one duplicated invoice. Every file is stamped SYNTHETIC. The committed files are text/CSV (the eval set adds 8 PNGs). `scripts/render_messy.py` can render PDFs and photo-like PNGs, but its output is git-ignored and was not part of any recorded evaluation, so the PDF path has never been evaluated.

## Run it
Requires Python 3.12 (pinned in `.python-version`).

    make setup                               # virtualenv + hashed lockfile
    pip install --require-hashes -r requirements.lock   # runtime packages only, hashed, at the tested versions (tests/test_lockfiles.py keeps it in step)
    make test-baseline                       # offline suite in a throwaway copy, keys scrubbed, network isolated if the host allows
    make verify-m0                           # fresh baseline + audit + checks that docs/STATUS.md cites real paths and test IDs
    make eval-metrics-test                   # M1: metric maths, injected faults, bytes-to-adapter, guards (offline)
    make eval-regression-offline             # M1: manifests valid and frozen; regex baseline on the frozen 53 equals its snapshot
    make verify-m1                           # M1: all of the above plus rescoring, live-guard transcript and a deliverables check
    make migrate-test                        # M2: migrations on a real throwaway PostgreSQL (needs PostgreSQL 16 server binaries): upgrade, drift, concurrency, rollback + forward recovery
    make test-isolation                      # M2: two fictional practices attacked by UUID substitution at the API AND database layer, as the real runtime roles
    make verify-m2                           # M2: all M2 tests, restart/crash survival, lifecycle transcript, 66-defect negative check and a deliverables check
    make setup-clamav                        # M3a: install ClamAV and download its signatures (root; network to the Ubuntu mirrors and database.clamav.net)
    make verify-m3a                          # M3a: intake tests (every fixture end to end), upload faults incl. real crashes, the real scanner, lifecycle transcript, 53-defect negative check
    make verify-m3b                          # M3b: client links (database and HTTP), previews, link faults, real-browser page tests with axe-core, lifecycle, 48-defect negative check
    make verify-m3                           # M3: verify-m3a then verify-m3b
    make verify-m4                           # M4: extraction (units with property tests, database, worker, API, eval kit v3), provider faults incl. a real crash, lifecycle, 57-defect negative check
    make verify-m5                           # M5: checklist (units, named safety suite, eval harness, database, API), properties, lifecycle, planted-defect negative check
    make verify-m6                           # M6: drafts and approval (API, database), the staff screen in Chromium (axe, keyboard, CSP, 390 px and desktop), lifecycle, demo self-check, negative check
    make verify-m7                           # M7: send intents through the loopback test transport (off by default; no real email possible), send races, webhooks, lifecycle, negative check
    make verify-m8                           # M8: hand-off to the accountant's own mailbox (Gmail compose link, mailto:, copy), send reports, four-eyes, "not delivered", Chromium, lifecycle, negative check
    make verify-m9                           # M9: the review screen (/review): queue rules, the two read-only endpoints, Chromium at 390 px and desktop (axe), lifecycle, dense demo check, negative check
    make verify-m10                          # M10: the public DocsDue demo site (separate read-only app, pilot form): HTTP and abuse tests, PostgreSQL, Chromium (axe), lifecycle, negative check
    make demo                                # M6: the local end-to-end demo (synthetic, this machine only); prints sign-in links
    make demo-dense                          # M9: the same demo with seventeen more fictional jobs in every review-queue state
    make eval-live PROVIDER=gemini:<pinned-model-id> DATASET=data/eval/manifests/dev_v1.json CONFIRM_SYNTHETIC=1   # LIVE, frozen manifests only, synthetic only; needs GEMINI_API_KEY in the environment
    .venv/bin/python -m pytest tests -q      # run the tests directly (several write into outputs/)
    .venv/bin/python scripts/generate_synthetic.py   # optional: regenerate the pack
    .venv/bin/python src/checklist/engine.py         # run rules over all 9 clients

Example output:

    vat02  vat_quarterly -> purchase_invoices:unclear (no VAT number visible on: purchase_invoice_01.txt);
                            bank_statements:missing (months missing: 2026-03); credit_notes:missing (none received)

## Continuous integration
Every push and pull request runs `.github/workflows/ci.yml`: lint, format, types and a code security scan. The code is **not** clean under those four: each holds pre-CI findings in a committed, dated baseline (1463 lint, 222 unformatted files, 90 type errors, 57 reviewed security findings: what main held when the gate arrived, plus what PRs #72, #73 and #74 brought in, each acceptance dated in its file's ledger), which new code may not add to and which is to be burned down, `pip-audit` on every lockfile, and the whole test suite on Python 3.12 and 3.13 with PostgreSQL 16, ClamAV and Chromium. See [`ci/README.md`](ci/README.md).

## Data sources
- Record requirements: public gov.uk guidance (links in each rules file and below)
- Planned: Companies House API (free) for real company names and accounting dates
- Client documents: synthetic only

Sources used for the rules:
- https://www.gov.uk/self-employed-records/what-records-to-keep
- https://www.gov.uk/self-employed-records
- https://www.gov.uk/self-assessment-tax-returns/deadlines
- https://www.gov.uk/running-a-limited-company/company-and-accounting-records
- https://www.gov.uk/charge-reclaim-record-vat/keeping-vat-records

## Pipeline, chase, dashboard, n8n (scaffolds, built locally)
    python src/pipeline.py data/synthetic_clients/vat02        # docs -> extraction -> checklist -> chase draft -> outputs/vat02.json
    python src/approve.py vat02 --user <name>                  # human approval -> outbox/vat02.json (READY_FOR_HUMAN_SEND, no send)
    streamlit run src/dashboard/app.py                         # board + draft review + approve button
- `src/chase/chase.py`: deterministic templates, approval gate (only a named human), reminders at day 3/7/14 that re-check what is still missing. Contains no send function by design.
- `n8n/missing_docs_intake.json`: draft workflow (webhook -> pipeline -> IF missing -> wait for human -> record approval). **Do not import or run it.** It pastes webhook and query-string fields into shell commands and takes the approver name from an unauthenticated query string (`docs/RISK_REGISTER.md` R6), and it has never been run inside n8n.
- Offline default extractor is the regex baseline (not AI). Live runs need API keys.

## Reconciliation and the harder eval set (built locally)
- `src/reconcile/reconcile.py` matches invoices to bank lines (same amount, counterparty in the bank description, paid within 60 days), and reports unmatched invoices (with reason: no bank line / amount differs), duplicates and bank lines with no invoice. 6 synthetic cases in `data/recon_cases/` (all paid, unpaid, short-paid, duplicate, late, mixed) with ground truth; tests pass.
- `data/evalset/`: 53 labelled synthetic documents: clean, British text dates, numeric dates, OCR-damaged text, photo-like PNGs, documents from the wrong tax year, documents addressed to someone else, and junk (menus, personal messages). Regenerate with `scripts/generate_evalset.py`.
- `src/validate.py` flags wrong year / wrong client / not a business document with plain rules after extraction.
- Legacy run (deprecated: its accounting is lossy, see `docs/RISK_REGISTER.md` R9): `python src/extract/run_eval.py --set evalset --provider gemini,gemini_backup,groq`, then `python src/extract/make_report.py` writes `evals/REPORT.md`. For `--set evalset`, image documents are sent as images regardless of `--inputs`. Use the M1 eval kit below for anything new.
- Recorded live result: `evals/report_evalset_text_gemini_v2.json` (Oct 10, 2026) is a **primary-Gemini-only** run (`gemini-3.5-flash-lite`, prompt v2) on the 53-doc evalset: 45 text files and 8 PNGs, **no PDFs**. All 53 documents were answered by primary Gemini with no failovers: doc_type 53/53, date 49/49, total 49/49, counterparty 46/49 (93.9%), planted-issue labels 53/53. `evals/REPORT.md` also has a `chain(gemini,gemini_backup,groq)` section with identical numbers, but **no raw chain JSON exists in the repo**, so it is not evidence about the backup providers. Synthetic data, one run.
- The regex baseline (not AI) stays in the report as the floor. Its committed reports (clean set 100%; hard set 66% doc_type, 55% date/total, 74% counterparty) predate the current scorer, and regenerating from current code gives different hard-set numbers (`artifacts/milestones/M0/baseline_eval_drift.json`).

## Evaluation kit (M1)
- Sets (all synthetic): `data/eval/manifests/regression_v1.json` (the original 53 documents, labels unchanged), `dev_v1.json` (126: for choosing prompts and thresholds) and `heldout_v1.json` (248, 228 extractable: scored once, via `--final`). Each manifest records sha256, MIME, modality, labels, period and review status per file; `FROZEN.json` pins the hashes. Regenerate with `scripts/generate_eval_sets.py`.
- Every document ends as processed, failed or unsupported with a reason, and the counts reconcile to the manifest total; failures count against end-to-end rates. A report shows per-field outcomes (correct, wrong, hallucinated, missed, correct null), issue-detection confusion with precision/recall, review rate, silent errors, latency and tokens. Cost is reported only if you supply prices.
- Labels are written by the generators and **have not been independently reviewed**; see `docs/EVAL_LABELLING.md`. No live model has been scored on these sets yet. Offline runs use the regex baseline (not AI) and an oracle that tests the harness.
- Reports are written to `evals/m1/runs/<run>/` (`raw.jsonl`, `report.json`, `report.md`); `PYTHONPATH=src python -m evalkit rescore evals/m1/runs/<run>` recomputes a report from the raw record.

## Identity and tenant isolation (M2)
- PostgreSQL 16 with schema `mda`; staff authenticate with JWTs from an external identity provider (not chosen yet; the tests mint their own tokens). Authorization is in the database: forced row-level security, a revocable membership table, MFA required for admin, an audit log that is append-only for runtime roles while its protective triggers are enabled (the owner/superuser gap is R31), and an immutable demo/staging/production declaration that stops real and synthetic tenants sharing a database. Design and limits: `docs/DECISIONS.md` ADR-007, `docs/RISK_REGISTER.md` R26 to R31.
- Local use (synthetic data only): provision roles (`python -m mdb.roles provision`), `python -m mdb.migrate up`, `python -m mdb.migrate declare-environment demo`, `python -m mdb.seed --environment demo --store-dir <dir>`. `artifacts/milestones/M2/lifecycle_transcript.txt` shows the exact commands, outputs and exit statuses. Passwords come from `MDA_*_PASSWORD` environment variables only. Operator kill switch for one staff user across all practices: `python -m mdb.users disable|enable|revoke-sessions --user <uuid>` (service role; audited as the system principal). Audit check: `python -m mdb.audit verify` (exits 1 if the hash chain is inconsistent; store the printed chain heads off-database, R31).
- Uploads go through intake (M3a), below.

## Secure intake (M3a)
- `POST /v1/tenants/{t}/jobs/{j}/uploads?filename=...` (signed-in reviewer or admin) stores the file in a separate **quarantine** directory and answers `202` with its state; sending the same bytes to the same job again returns the same upload. `GET /v1/tenants/{t}/uploads/{id}` gives the state (`quarantined`, `clean`, `rejected`, `duplicate`, `needs_attention`) with a plain-English message. Nothing can be downloaded until the worker has released a clean copy.
- The worker (`python -m intake.worker`, service role) scans with ClamAV (fail closed: no scanner means the file waits), validates by content in an isolated parser process with no network, no secrets and no root, and releases PDF, PNG, JPEG or safe CSV (formula cells neutralised, numbers kept). Archives, Office files, programs, encrypted or scripted PDFs and disguised files are refused with a reason. Operator: `python -m intake.ops health|retry|sweep`.
- Needs `MDA_QUARANTINE_DIR` (separate from `MDA_STORE_DIR`) and `MDA_CLAMD_SOCKET`. Production deployments refuse uploads in the database until hosting exists. Client upload links, the upload page and previews: below. Design and limits: `docs/DECISIONS.md` ADR-008, `docs/RISK_REGISTER.md` R32 to R35; evidence `artifacts/milestones/M3a/`.

## Client upload links and previews (M3b)
- A reviewer or admin creates a link for one job: `POST /v1/tenants/{t}/jobs/{j}/links` with optional `expires_in_days` (1 to 30, default 14), `max_files` (default: what the job can still take, at most 20) and `access_code: true`. The answer holds `url_path` (and `url` when `MDA_PUBLIC_BASE_URL` is set, https only) and the access code: **both are shown once**; send the code by a different channel from the link. `GET .../links` lists links with their status; `POST /v1/tenants/{t}/links/{id}/revoke` ends one for good.
- The client opens `/u/<token>` on any phone or computer, with no account: a plain page (no JavaScript needed) showing the practice name and the period, where they choose files (PDF, PNG, JPEG photos, CSV; 20 MB each, 10 per send) and see each file's state in words. Files go into the same quarantine, scan and sandbox as staff uploads.
- Staff see previews of clean files: `GET /v1/tenants/{t}/uploads/{id}/previews` and `.../previews/{page}` (PNG pages, or neutralised CSV rows as JSON), rendered by the worker in the sandbox when the file is released; every view is audited.
- Run the API with **`uvicorn --factory api.app:app_from_env --no-access-log`**: the token is in the URL path, and an access log would record it (R38). `MDA_LINK_COOKIE_INSECURE=1` turns the cookie's Secure flag off for a local http server only. Design and limits: `docs/DECISIONS.md` ADR-009, `docs/RISK_REGISTER.md` R36 to R38; evidence `artifacts/milestones/M3b/`. The browser tests need Playwright's Chromium (`python -m playwright install chromium` where it is not preinstalled).

## Evidence-backed extraction (M4)
- When a file is clean, the worker (`python -m intake.worker`, which also runs extraction) reads the released copy's own text in the sandbox and asks the practice's approved model for what is visible: per field the original text, the page and a verbatim quote. Our code interprets it (UK day/month dates, amounts as decimals with the currency that is written) and checks every value against the document's own text. A value is `verified` only if its quote is on that page, contains it and reads one way; otherwise it goes to review with its flags (`ambiguous_date`, `currency_unknown`, `quote_not_found`, `no_text_layer`...). Model confidence is never used. Verified means the value is in the document, not that it is the right field; accepting a document against a requirement is M5.
- Staff: `GET /v1/tenants/{t}/documents/{id}/extraction` (values, evidence, flags, state), `.../extraction/attempts` (raw replies with `?include_raw=true`, admins only), `POST .../documents/{id}/reviews` (`{"version", "reason", "changes": [{"field", "action": "confirm"|"correct"|"clear", ...}]}`; 409 if someone changed it first), `GET .../reviews` (history), `POST .../extraction/retry` (after a failure), `GET`/`PUT /v1/tenants/{t}/extraction-policy` (admins choose among approved configs, within 3 calls per document, 60 per job and 300 per practice per day).
- Nothing runs until a model config is approved: the operator runs `python -m extraction.ops approve-config --provider gemini --model gemini-3.5-flash-lite --key-env GEMINI_API_KEY --pdf --images --eval-report <report.json> --approved-by "<who, naming the run>"`, which accepts only a dev_v1 eval of exactly that model with this code's prompt and schema (v4.1 and schema 4 since decision A; the October approval was for v3 and schema 3, so the worker uses no config until v4.1 is approved). Produce that report with your own key (synthetic data only): `make eval-live PROVIDER=gemini:gemini-3.5-flash-lite DATASET=data/eval/manifests/dev_v1.json CONFIRM_SYNTHETIC=1 SCHEMA=v3` (results in `evals/m4/runs/`). Approved on 12 Oct 2026 on run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z`; record in `evals/m4/approvals/`. `extraction.ops list-configs|retire-config|health` for the rest. Design and limits: `docs/DECISIONS.md` ADR-010, `docs/RISK_REGISTER.md` R39 to R41; evidence `artifacts/milestones/M4/`.

## Checklist and missing-item decisions (M5)

- **What it does:** a job is pinned to a versioned requirement template; VAT quarterly is the supported pilot workflow, and Self Assessment and limited-company year-end are regression fixtures. `GET /v1/tenants/{tid}/jobs/{jid}/requirements` returns, for every item:
  - its state (`complete`, `missing`, `unclear`, `not_applicable` or `waived`) and the reasons;
  - the accepted evidence, and gaps worked out to the day;
  - a plain-English explanation and a request built from structured facts only.
- **How documents count:** a person accepts or rejects documents, answers the template's questions, confirms sets and waives items, always with a reason. Every write sends the checklist version it saw (409 otherwise). An admin may switch on automatic acceptance for checked documents; it is off by default.
- **Templates:** publish the built-ins once per deployment with `python -m requirements.ops publish-builtins` (operator); validate them offline with `python -m requirements.ops check-builtins`.
- **Evaluation:** `make eval-checklist-dev` any time. `make eval-checklist-heldout` runs once per engine version and is recorded in `evals/m5/heldout_ledger.json`.
- **More:** design in `docs/DECISIONS.md` ADR-011 and `docs/milestones/M5.md`; evidence in `artifacts/milestones/M5/`.

## Staff screen, drafts and approval (M6)

- **Run the demo:** `python scripts/demo.py` (or `make demo`).
  - **On macOS** run `MDA_DEMO_NO_NETNS=1 python scripts/demo.py`. It is demo-only and never on by default, and no deployment uses it. Everything it changes lives in `scripts/` and is printed as the demo starts:
    - the parser sandbox does not require a network namespace ("network isolation OFF");
    - the demo's sandbox child asks for every usual limit, but lowers one above the machine's hard maximum and leaves unenforced one macOS refuses (it refuses the memory limit), naming each;
    - PostgreSQL 16 is found in Homebrew (`/opt/homebrew/opt/postgresql@16/bin`) or Postgres.app;
    - the socket directory is `/tmp`;
    - PostgreSQL uses the C locale if the Mac has no C.UTF-8;
    - it refuses to run as root.
    - the demo's work directory is resolved to its real path (macOS: `/var` is a symlink to `/private/var`, and the object store refuses symlinked roots), so no `TMPDIR` export is needed;
    - if `DYLD_LIBRARY_PATH` is set (for example `$(brew --prefix expat)/lib`), that one variable, and nothing else, is passed to the parser child. The sandbox otherwise starts the parser with `LANG` only.

    If the sandbox still cannot run, the demo stops and prints the exact reason.
  - It builds a throwaway database and puts three fictional VAT jobs through the real intake and extraction workers, with a fake scanner and a fake model.
  - It serves the staff screen at `http://127.0.0.1:8765/staff` (this machine only) and prints one sign-in link per fictional person.
  - Everything is deleted when it stops.
- **What the screen does:** the board filters jobs by what needs doing. A job shows its checklist with the reasons and evidence. Staff accept or reject documents, answer questions, and confirm or waive items.
- **Drafting a chase:** a draft asks only for missing items, in words built from the checklist. Every edit is a new version.
- **Approval:** an approval binds the exact message, recipient and checklist version, and goes stale on any change.
- **No sending:** an approved draft is **exported for a person to send**. The system sends nothing.
- **Hand-off (M8):** an approved draft opens pre-filled in Gmail or your mail app (or copies as text); you press Send in your own mailbox. Staff say whether it was sent; a bounce flags the job "not delivered" and is never retried. Four-eyes approval is an optional per-practice setting. Design in ADR-014 and `docs/milestones/M8.md`.
- **More:** design in `docs/DECISIONS.md` ADR-012 and `docs/milestones/M6.md`; evidence, including screenshots, in `artifacts/milestones/M6/`.

## The accountant review screen (M9)

- **Run it:** `python scripts/demo.py --dense` (or `make demo-dense`; on macOS add `MDA_DEMO_NO_NETNS=1`). It shows exactly 20 fictional VAT jobs, on every run (the dense demo seeds no other jobs), in every state: not delivered, wrong period, wrong client, unreadable, waiting for a person, a question, missing, awaiting approval, approval no longer valid, ready to send, reported not sent, waiting on the client, being read, complete. Open the printed `/review` link (this machine only; the `/staff` link signs in the same way).
- **Queue (the default home):** lanes on the left, the job list sorted by severity then due date in the middle, the selected job on the right. Keys: `J`/`K` move, `Enter` reviews evidence, `D` opens the chase draft, `/` searches, `1`–`4` pick a lane, `0` shows all, `Esc` goes back. Keys only move; every decision needs a typed reason. The only bulk action is a CSV export.
- **Evidence review:** the document's own words pinned beside the finding (Expected against Observed), with explicit verbs that each need a reason. "This decision does not approve an email."
- **Chase draft:** built from checklist facts only. Open in Gmail stays disabled until you approve this exact message, and any edit locks it again. The proof chain shows Draft, Approved (with the full fingerprint), Opened in Gmail and Reported sent. Opening Gmail is not proof of sending, and a report is not a delivery receipt.
- **Clients** (the rail) lists every client in the same shell, the one needing attention first, with each client's jobs.
- **Age** is how long a job has been in its current state (since the document arrived, the chase was opened, and so on). The dense demo's synthetic history is moved back a few days to weeks so ages vary.
- **Due dates** are derived for VAT jobs (period end + 1 month + 7 days) and labelled "(derived)"; they are not tax advice (R51).
- **Demo-ready, not deployed.** The two new endpoints are read-only (`GET /queue`, `GET /drafts/{id}/proof-chain`). More: ADR-015 and `docs/milestones/M9.md`.

## The public DocsDue demo site (M10; built, NOT deployed)

- **Run it locally:** `make demo-public`, or `cd src && MDA_PUBLIC_DEMO=1 python -m public.serve`, then open http://127.0.0.1:8080. It is a separate app: no staff API, no sign-in, no uploads, no model call, nothing sent.
- **The demo** is a fixed synthetic dataset (20 fictional VAT jobs) recorded from the dense demo by `make demo-snapshot`, and served read-only. Every action shows "Demo only: nothing is saved or sent".
- **The pilot form** stays closed until `DATABASE_URL` is set (see `.env.example`). Who runs the site, the contact address and the hosting are constants in `src/public/business.py`; the legal pages (privacy, terms, cookies, refunds) are drafts in `src/public/legal.py`, not yet reviewed by a solicitor. The SQL is in `db/public/`. Read requests with `python -m public.pilot list` (from `src/`).
- **Deploying** is the operator's manual step, after approval: `docs/DEPLOY_DEMO.md` (`render.yaml` and `requirements-public.txt` are ready; nothing has been deployed). Before recording, wake it with `python scripts/warmup.py <url>`.
- More: ADR-016 and `docs/milestones/M10.md`.

## Running a sample for a firm

A private sample run for one firm that has agreed to a pilot: a few example documents in, one HTML report out, opened on your own computer. It is not part of the public site, nothing is hosted, and nothing is sent. The report shows the checklist for the period, which documents match an item, which are missing, from the wrong period or unsupported (with the reason for each), a chase email DRAFT for a person to review, and what a person must check. Every page carries the banner "Sample run on fictional or anonymised examples. Not a client record. Nothing is sent."

**The rule: real client records never go in the folder.** Only fictional examples, or examples anonymised before they reach us: no real names you would not publish, no real bank details, no real addresses. The tool refuses the whole run, writes no report and says which file and which line, if a file's name or text looks like a sort code (12-34-56, or six digits after "sort code"), an eight-digit account number or a UK IBAN. It never prints the number. It cannot prove a file is fictional, so a person checks every file before running it. A date written 01-04-26 looks like a sort code, and an eight-digit reference looks like an account number: write dates in full (1 April 2026) and shorten references.

Steps (from the repository root, with the virtualenv from `make setup`):

1. **Make a folder for the run outside the repository**, for example `~/sample-runs/firm-a/`, with an `input/` folder inside. Put at most 20 example documents in `input/`: PDF with a text layer, or CSV. A Word or Excel file, an archive or a password-protected PDF is refused by the same intake checks as the product. A photo or a scan is listed for a person to read: the sample run has no image reader.
2. **Check every file by eye** before going further: fictional or anonymised, nothing real.
3. **Write `checklist.yaml`** beside `input/`. Copy `artifacts/firm_sample_run/checklist.yaml` and change it: `template` (a built-in template, `vat_quarterly`, `ltd_year_end` or `sole_trader_sa`, or a path to a template YAML), `client` (the made-up name on the examples), `period` (`start` and `end` as YYYY-MM-DD), `facts` (answers to the template's questions; any left out become questions in the report), `practice`, and `recipient`, which must be a made-up address on a reserved domain such as `name@client.example.test`.
4. **Run it:**
   `PYTHONPATH=src .venv/bin/python -m sample_run --checklist ~/sample-runs/firm-a/checklist.yaml --documents ~/sample-runs/firm-a/input --out ~/sample-runs/firm-a/report.html`
   Exit code 0 means the report was written; 2 means the run was refused, with each reason printed; 1 means something else failed.
   If it prints a WARNING naming files the guard could not read (a photo, a scan or a refused file), a person checks those files by eye: the guard only screens text it can read.
5. **Open `report.html`** in a browser and read "What a person must check" first. It loads nothing from the internet and runs no script.
6. **Send the firm only the report**, after a person at our end has read it. The chase email in it is a DRAFT: this kit cannot send email, and the firm decides whether to use it.

How it decides: each file goes through the product's own intake checks and sandboxed text reading. A simple label reader (not a model) finds labelled values such as "Invoice date:" or "Statement period:", and the product's verifier keeps only values confirmed against the document's own words. The product's checklist engine and chase composer, unchanged, do the rest. Under the product's default policy a person accepts every document, so a document that passes every check is shown as matching an item, waiting for a person. The example in `artifacts/firm_sample_run/` (six made-up documents for a made-up bakery, with its report and screenshots) is rebuilt by `make firm-sample-demo`. Tests: `tests/test_sample_run.py`.

## The firm demonstration (prompt v4.3, made-up pack)

`make firm-demo` runs a local demonstration for a UK firm: twelve made-up documents for one VAT quarter in; present, missing and needs a
human look out, read by prompt v4.3, with the measured limits printed **before** any result (four-field accuracy with its denominator, silent
errors, provider errors, the like-for-like baseline of prompt v3 on the same files and labels, and the two October v3 figures with the
label set each was scored on). It replays the one recorded
reading of the pack: no network, no key, no cost. `make firm-demo LIVE=1` reads the pack again with Gemini. It reads only the made-up pack.
v4.3 is a draft prompt and has not passed the product's approval gate. Details, the pack and the recording: `docs/firm_demo/README.md`.

## Companies House and Supabase (built, not yet run live)
Both need keys you create yourself. Keys live only in environment variables; never commit them.
- **Companies House** (`src/companies_house/ch.py`): looks up a company number and returns the real accounting period, accounts due date and confirmation-statement date. If a client profile has `company_number` and `CH_API_KEY` is set, the pipeline uses the real period for the monthly bank-statement check, so a company with a 30 June year end is checked for Jul-Jun, not Apr-Mar. Try: `CH_API_KEY=... python src/companies_house/ch.py <company number>`. Tested against a fixture shaped like the official API response (fictional company); no live call has been made yet.
- **Supabase**: `python scripts/apply_schema.py` creates the tables from `db_schema.sql` (idempotent, Row Level Security on, so the public anon key can read nothing). Needs `SUPABASE_DB_URL` (Project Settings > Database > Connection string). `python src/db_sync.py` then upserts pipeline results through the REST API using `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` (backend only).

## Extraction + eval (built)
`src/extract/providers.py` hides the model behind one interface. Choose with `--provider gemini|groq|openai` and set the key as an environment variable (`GEMINI_API_KEY`, etc.). Keys are never stored in the repo.

    python src/extract/run_eval.py --provider regex_baseline     # DEPRECATED legacy runner, offline harness check
    GEMINI_API_KEY=... GROQ_API_KEY=... python src/extract/run_eval.py --provider gemini,gemini_backup,groq   # DEPRECATED legacy runner (GEMINI_API_KEY_BACKUP = second Google account); prefer `make eval-live` above

The `regex_baseline` provider is not AI. It parses the clean text files and scores 100% on them, which only proves the harness works. Real accuracy numbers come from LLM runs; so far that is the one primary-Gemini run on the 53-document evalset described above (text plus 8 PNGs, no PDFs). Scores are written to `evals/`.

### Gemini provider operation
- `gemini_backup` (deprecated legacy runner and pipeline only) is **not approved** for evaluation (removed from `evals/m1/approved_providers.json` on 12 Oct 2026), and the M4 path never uses it. It defaults to `gemini-3.5-flash-lite`. **Unverified in this repo:** that the backup key works for text or PNG input. The only test (`tests/test_fallback.py::test_backup_uses_proven_default_model`) checks the default model string with no network, no preflight output is recorded, and the recorded eval was answered entirely by primary Gemini. To check your own keys, run `python src/extract/providers.py`; it prints status only and never keys.
- An explicit Gemini quota-exhausted response disables that provider for the remainder of the process, so the fallback chain moves on without retrying it for every document. Transient Gemini 429/5xx/network failures get one short retry before normal failover. Groq remains text-only and is skipped for image inputs.

## Known limitations
- The pipeline feeds AI extractions into the checklist engine, and extraction accuracy is measured against ground truth on 53 labelled synthetic documents (see `evals/REPORT.md`). These are test-set results, not a real-client study or a production guarantee.
- Rules are record checklists, not tax advice, and cover common cases only. A qualified accountant must confirm what a client needs.

- The SA retention-period note in `sole_trader_sa.yaml` is unverified.
- Requirement completeness is limited to the configured rules and period labels. Document dates are not yet checked against the job period in the pipeline, so an out-of-period document can currently satisfy a requirement (`docs/RISK_REGISTER.md` R1).
- Do not send real client documents through any provider here; the free-tier model chain is for synthetic data only.
- **The issuer field (v4.1, decision A, draft).** Until v4.1 the product had no issuer field, and because of that it could not distinguish a document the client issued from one addressed to the client. v4.1 reads the issuer and decides the direction of an invoice from the CHECKED issuer and addressee against the client's names (`src/requirements/direction.py`); a type that rule changes always waits for a person. The dev_v1 and regression_v1 sales invoices were rewritten to print their issuer; their new labels were proposed, and the owner approved them for those 61 rewritten sales invoices on 10 Dec 2026 (`label_changes` in each manifest, `docs/EVAL_LABELLING.md`); the `issuer` labels added to the purchase documents are not part of that decision and still await him. heldout_v1 was not touched and still carries the old sales-invoice layout. `party: issuer` checklist items still go to a person (`client_not_checkable`).
- **v4.1, measured once (9 Dec 2026).** On dev_v1 all four fields scored **80/116** on dev_v1 manifest v3 as it then stood, `c41b0f64c7f8e3a3`: the same 126 files and the same label values as v4.3 below, differing from its `7ab7831761d04d98` only by the approval record added on 10 Dec. It is not compared with the 108/116 rescore (manifest v2, `d536dfea97925c08`), which used a different label set on the old fixtures. On the same files and label values the prompt v3 baseline scores 68/116 (`7ab7831761d04d98`), so 80/116 sits above it, not below. It carried 2 silent errors: on purchase documents the model puts the supplier under `issuer` and leaves `counterparty` empty. Not approved, not re-tuned; details in `evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261209T211520Z/MEASUREMENT_NOTES.md`. Gemini tier for that run: undetermined, because the key is injected by the proxy and its project is not visible from the session; the run assumes the free tier.
- **v4.2, the one fix for those silent errors, measured once (9 Dec 2026):** **96/116** on all four fields (dev_v1 manifest v3 as proposed, c41b0f64c7f8e3a3), again on the same files and the same label values, and not compared with the 108/116 rescore (manifest v2, d536dfea97925c08), which used a different label set; 0 silent errors, 0 provider errors. Purchases recovered (no counterparty missed), but on 9 sales-invoice pictures and scans and one wrong_client case the model now gives the issuer as the counterparty. Not approved, not re-tuned. Details in `evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261209T222426Z/MEASUREMENT_NOTES.md`; Gemini tier undetermined, as above.
- **v4.3, the one fix for that new error, measured once (10 Dec 2026):** 106/116 on all four fields, 0 silent errors, 1 provider error (HTTP 503 on dev-111). The sales counterparty is the customer billed again (issuer given as counterparty: 10 in v4.2, 0 here); purchases unchanged. **106/116, measured on dev_v1 manifest v3 at `7ab7831761d04d98`, with the labels approved on 10 Dec for the 42 rewritten sales invoices in dev_v1; no v4.4 was started.** The stored October 106/116 came from a different document and label set (manifest v1, `7a159017f7ddee2c`), and 108/116 from another again (manifest v2, `d536dfea97925c08`): both are not compared with this run. The like-for-like comparison is prompt v3 on these same 126 files and the same label values: 68/116 = 58.6% (`7ab7831761d04d98`), against 106/116 here. 40 of v3's 48 counterparty misses are the rewritten sales invoices, where v3 named the client as the counterparty: it has no field for the issuer, so it cannot follow the convention v4.3 follows. The gap is the target moving, not v3 getting worse. The series on those same files and label values runs v3 68/116 (`7ab7831761d04d98`), v4.1 80/116 and v4.2 96/116 (both `c41b0f64c7f8e3a3`), v4.3 106/116 (`7ab7831761d04d98`), each version fixing a specific error the previous one showed. v4.3 is the only version measured after the approval, and the only one that follows the issuer convention. Details in `evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T033204Z/MEASUREMENT_NOTES.md`.

## Roadmap
The early day-by-day roadmap is complete or superseded. Current gaps, risks and the proposed next steps are in `docs/STATUS.md` (section 6), `docs/RISK_REGISTER.md` and `docs/DECISIONS.md`.

## Safety principles
- Human approves every outgoing email
- Synthetic data only; no real financial data in this repo
- No tax advice, no filing
- AI drafts and extracts; deterministic rules decide

## License
TBD

Recorded evaluation (one run, 53 synthetic documents, primary Gemini only): document type 53/53, date 49/49, total 49/49, counterparty 46/49 (93.9%), planted-issue labels 53/53; OCR-noisy text is the weak spot at 4/7 fully correct. These are synthetic results, not real-client accuracy, and the backup providers were not exercised. Details and caveats: `docs/STATUS.md` section 3.

