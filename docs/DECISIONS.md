# Decisions

Architecture decision records. Status is one of Proposed (needs founder confirmation), Accepted, or Superseded. Nothing here was priced against live vendor quotes: cost lines say what must be measured, not what it costs.

## ADR-001 Smallest architecture that meets the supervised-pilot scope

Status: **Proposed**. Needs founder confirmation of the UI stack before M6 and of hosting before M2. Does not affect M1.

### Context
The repo is a ~900-line Python prototype: a deterministic rules engine, provider-agnostic extraction, a chase drafter, a local approval step, a Streamlit scaffold and local JSON state. It has no authentication, no tenant model, no durable queue, no file storage and no JavaScript. The pilot scope (one practice, one operator, a capped number of VAT-pack jobs, review-only or manual send) needs persistent state, authenticated staff, safe uploads, asynchronous processing and an audit trail. `docs/STATUS.md` has the exact gaps.

### Decision
Keep the proven domain code and wrap it; add only what the scope forces.

```
 staff browser ──HTTPS──► API (FastAPI modular monolith)  ──► Postgres (one schema, tenant_id on every row, RLS)
 client phone ──upload link─►   │  authn/z, jobs, requirements,        ▲        ▲
                                │  reviews, drafts, approvals, audit    │        │
                                ▼                                       │        │
                         private object storage (quarantine → clean)    │        │
                                │                                       │        │
                                ▼                                       │        │
                    worker (one service, Postgres-backed queue + outbox, SKIP LOCKED)
                       scan/validate → extract (no tools, no secrets) → checklist → draft
                                │
                                └─► optional later: one sandbox-tested email adapter (M7)
```

- **Domain library, unchanged in behaviour**: `src/checklist/engine.py`, `rules/`, `src/extract/` (providers, prompt), `src/validate.py`, `src/chase/chase.py` drafting. Fixes come milestone by milestone (see `docs/RISK_REGISTER.md`), each behind a failing test first.
- **API**: FastAPI modular monolith, one deployment. Endpoints as in the build brief, adjusted only with reasons recorded here.
- **Worker**: one deployment polling a Postgres table (transactional outbox, `FOR UPDATE SKIP LOCKED`). No Redis, no broker, no second datastore.
- **Database and storage**: managed Postgres (Supabase is the current candidate because a project already exists; this is a hosting choice, not an architectural dependency) plus a private bucket. Isolation enforced at the database layer, tested with the runtime role, not only in the API.
- **Auth**: an established auth service; roles admin/reviewer/read-only; MFA for privileged users. Choice of service pending (blocks M2).
- **UI**: see alternatives; default below.
- **Streamlit**: stays as a local legacy/demo tool, never a public security boundary.
- **n8n**: not in the core path. At most an optional adapter later. The current workflow must not be imported (R6).
- **Model providers**: pinned model IDs, an approved allowlist per data purpose, bounded retries, caps per job/tenant/day; if every permitted provider fails the upload stays and goes to human review. Free-tier providers only ever see synthetic data.

### Alternatives considered
| Option | For | Against | Verdict |
|---|---|---|---|
| Keep Streamlit and call Supabase directly | Nothing new to build | No real auth, no tenant boundary, unsafe HTML rendering, single process | Rejected for anything holding client data |
| **FastAPI + worker + Postgres + server-rendered UI (Jinja/HTMX)** | One language, no JS toolchain, smallest surface, reuses domain code directly, easy to test | Fewer ready-made components; richer interactions (evidence preview, side-by-side review) need care | **Recommended default** |
| FastAPI + small React/TypeScript UI (the brief's default) | Best fit for an evidence-review screen, accessibility libraries | Adds a second language, build chain and dependency surface; the repo has no front-end code today | Acceptable if the founder wants it; decide before M6 |
| Django (auth, admin, ORM, migrations, CSRF built in) | Much of M2 and the staff UI comes free; strong security defaults | Heavier framework; domain code would sit beside the ORM rather than in plain modules; departs from the brief's default | Serious alternative; worth a one-day spike at the start of M2 |
| Agent framework or n8n as the orchestrator | Fast demos | Rules must decide, not an agent; authorisation and job state must not live in a workflow tool | Rejected |

### Consequences
- One schema, one API deployment, one worker deployment, one database: operating cost is bounded by those four items plus model usage. **Actual prices have not been looked up**; M2 must measure them.
- The queue lives in the same database as the data, so restore drills cover both.
- Choosing the UI later does not block M1 to M5, which are domain, evaluation and database work.

## ADR-002 Reproducible environment: Python 3.12, hashed lockfile, make interface

Status: **Accepted** (founder confirmed Python 3.12 and the defaults).

- `.python-version` pins 3.12. `requirements.txt` keeps loose runtime ranges; `requirements-dev.txt` adds pytest; `requirements-dev.lock` is generated with `uv pip compile --python-version 3.12 --generate-hashes` and installed with `pip --require-hashes`.
- Targets `make setup`, `make test-baseline`, `make verify-m0` run real checks, exit non-zero on failure and write evidence to `artifacts/milestones/M0/`. `make setup` saves its full transcript (install, `pip check`, package list) as `setup_transcript.txt`; `make verify-m0` also runs a negative check that corrupts a throwaway copy and requires the verifier to catch each planted error.
- The baseline is green only if every step exits 0: report generation, pytest, both offline evals and the engine CLI, with a junit file that shows tests ran (`tests/test_m0_audit.py`).
- To update dependencies, edit `requirements*.txt`, regenerate the lock, and rerun `make verify-m0`.
- Not done: CI. A workflow file needs a runner decision and workflow-write permission on the repo token.

## ADR-003 M0 changes no product behaviour; known defects are pinned by strict xfail tests

Status: **Accepted**.

- The brief asks M0 to report failures rather than edit them away, and says a new bug starts with a failing regression test. Seven confirmed defects therefore have tests that state the correct behaviour and are marked strict xfail with a risk ID (`tests/test_known_gaps.py`).
- A fix flips the test to XPASS(strict), which fails the run, so the marker, the register entry and the status matrix must be updated in the same change.
- Existing tests were not modified, including the one that enshrines the Gemini model auto-swap (R8).

## ADR-004 Evidence is produced in a throwaway copy and committed

Status: **Accepted**.

- `make test-baseline` copies the working tree (tracked plus untracked-not-ignored files, without `artifacts/`) to a temporary directory, scrubs secret-like environment variables, runs inside `unshare -rn` when the host allows it, and records whether isolation was in effect (`network_isolated`).
- Committed `evals/*.json` are never overwritten by M0. Differences between them and a fresh offline run are written to `artifacts/milestones/M0/baseline_eval_drift.json`.
- Committing generated evidence means it records the commit it ran on (`baseline.json` has `repo.commit` and `repo.dirty`); `make verify-m0` regenerates it.

## Open decisions for the founder

| Decision | Needed by | Default if unanswered |
|---|---|---|
| First supported workflow and pilot sponsor (VAT quarterly pack proposed) | M10; shapes M5 templates | VAT quarterly pack, three synthetic clients |
| Hosting region, database/auth provider, approved subprocessors | M2 | Spike Supabase and one alternative at the start of M2; no commitment |
| UI stack: server-rendered vs React; Django spike | M6 (spike at M2) | Server-rendered |
| Paid model policy, per-job and monthly cost cap | M4 | Synthetic-only on free tiers |
| Review-only vs separately authorised live sending, sending account | M7 | Review-only (copy/export) |
| Product name and spelling | any customer-facing copy | Keep "Missing-Docs Agent" as a provisional name |
| Data-processing terms, transfer assessment, retention | before any real document | Real uploads stay disabled |
