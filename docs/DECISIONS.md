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

## ADR-005 Evaluation architecture: manifests, one status per document, rescoring from raw output

Status: **Accepted** (founder confirmed on 12 Oct 2026 during M1 review).

- A **manifest** (`data/eval/manifests/*.json`) is the unit of reproducibility: per document sha256, bytes, sniffed MIME, modality, labels, flags, review status, plus the period and client. `FROZEN.json` pins each manifest's content hash; changing a frozen set means a new version, not an edit.
- Three splits: `regression_v1` (the original 53, unchanged), `dev_v1` (126, for choosing prompts and thresholds), `heldout_v1` (248, scored once per provider and prompt; the ledger records every look and every repeat reason).
- **Every document ends as exactly one of processed, failed or unsupported**, with a reason. End-to-end rates divide by everything expected to be extractable (a failure counts against the system); conditional rates are shown beside them, never alone. Unsupported files are refused by a content-based pre-flight before any provider call, and the planted reason is checked.
- The runner writes the raw per-document record (`raw.jsonl`: reply or error, sha256 and MIME actually sent, latency, usage, provider events) and the **status and scores are recomputed from that file** (`rescore`), so a report cannot drift from its evidence. Error text is scrubbed of credentials before it touches disk.
- Field outcomes are five-way (correct value, wrong value, hallucinated, missed, correct null) plus no_prediction. Issue detection reports the full confusion matrix, per-class precision and recall, and "real problem called fine" as the safety number. Review rate and silent-error rate use a stated auto-accept definition with a provisional confidence floor of 0.6 that is **not tuned** and may only be set from dev results.
- Cost is computed only from prices the founder supplies; none are assumed. Latency is p50/p95 over real provider calls.
- Alternatives rejected: patching the legacy runner (its accounting is wrong in shape, not just in a line) and a shared "skip" bucket (the thing M1 exists to remove).

## ADR-006 Live evaluation is allowlisted, pinned and synthetic-only

Status: **Accepted** (free-tier Gemini approved by the founder for a first dev-set run, 12 Oct 2026, with a pinned model ID and the key from the environment only).

- `make eval-live` refuses unless `CONFIRM_SYNTHETIC=1`, the provider is `name:model` with an explicit model ID (no auto-selection), the name is in `evals/m1/approved_providers.json`, and the dataset is a manifest. Held-out sets also need `FINAL=1`; a held-out run cannot override the threshold.
- The committed allowlist is `gemini` and `gemini_backup` (free tier, synthetic data only, as the founder stated). Groq and OpenAI are **not** listed; adding a name there is a founder decision.
- A live provider is given **only frozen manifests**: the file must sit in `data/eval/manifests`, be listed in `FROZEN.json` with a matching content hash, and every document path must stay under `data/`. A manifest that declares `synthetic: true` is not enough. This is checked before any credential is read.
- Live runs ignore `--out` and `--ledger` and always write to `evals/m1/runs` and the committed ledger. The first live run is on `dev_v1` only; held-out is not scored until prompts and the threshold are frozen.
- Missing credentials are reported by variable name only. Nothing in this repository stores or prints a key.

## ADR-007 Identity and tenancy: portable PostgreSQL, verified JWTs, row-level security driven by the request

Status: **Accepted** for the database and token approach (founder: "Portable Postgres + JWT", 12 Oct 2026). **Open:** which identity provider issues the tokens, and where the database is hosted.

- **Plain PostgreSQL 16, no vendor service.** Schema `mda`, plain SQL `NNNN_name.up.sql` / `.down.sql` migrations and a 200-line runner (`src/mdb/migrate.py`): one transaction per migration with its bookkeeping row, an advisory lock, SHA-256 drift detection of applied files, no gaps, a database may not be ahead of the code, destructive `down` needs `--confirm-destroy` and is refused on a production deployment. Any managed Postgres can host it.
- **Staff identity is a verified JWT from an external identity provider** (`src/api/auth.py`). Asymmetric algorithms only (RS256, ES256; `none` and shared-secret algorithms are refused), required `iss`/`aud`/`exp`/`iat`/`sub`, lifetime at most 12 h, `sub` must be the staff user's canonical UUID, keys from a JWKS file or an https JWKS URL (cached, rotation-aware; the fetch runs outside the lock; cached keys are served for at most one hour past a 5-minute TTL if the provider is down, then it fails closed; RSA keys under 2048 bits are refused). Clock leeway is 30 s on `exp`/`iat`, so a token is honoured up to 30 s past its expiry. MFA is recognised only from `amr` containing `mfa`. The API never issues tokens.
- **Authorization lives in the database.** The API connects as `mda_authenticator` (no privileges, NOINHERIT) and in each transaction does `SET LOCAL ROLE mda_authenticated` plus transaction-local `app.actor_id`, `app.tenant_id`, `app.mfa`, `app.token_iat`. Every table has row-level security **enabled and forced** with explicit policies. The `memberships` table is the source of truth (roles admin, reviewer, read_only; revoking takes effect on the next statement). `mda.actor_role(tenant)` returns no role when the membership is revoked, the user is disabled, the session was issued before the user's revocation watermark (or has no timestamp), or an admin session lacks MFA. Tenant data policies require both `tenant_id = app.tenant_id` and a role in that tenant, so a user in two practices only ever sees the one named in the request.
- **Seven roles, none privileged:** `mda_owner` (owns objects, runs migrations, can read nothing but its one bootstrap row), `mda_authenticator`, `mda_authenticated`, `mda_anon` (no privileges), `mda_service` (internal worker; not BYPASSRLS; must act as a registered service user inside one tenant), and two NOLOGIN definer owners: `mda_policy` (reads memberships/users for policy lookups) and `mda_audit` (the only role that can insert audit events). No DELETE or TRUNCATE is granted to anyone; no function is executable by PUBLIC.
- **Every write names an actor.** A trigger stamps `created_by`/`updated_by`/timestamps from the session (a payload cannot choose them), refuses writes with no actor, and refuses changes to `id`, `tenant_id` and creation columns. Composite foreign keys make a cross-tenant reference impossible. The audit log (`audit_events`) is append-only for the runtime roles while its protective triggers are enabled (the owner and a superuser can disable them; R31), is hash-chained per tenant (`prev_hash`, `row_hash`; `mda.verify_audit_chain()`, `python -m mdb.audit verify`), is written only by definer functions that fix the action, entity and detail shape (staff cannot choose them; only the internal service can record free-form events, tagged `source = 'service'`), records which columns changed but never their values, and is readable by tenant admins only.
- **Demo and real data cannot mix.** A one-row, immutable `deployment` table declares demo, staging or production; the database refuses real tenants in demo/staging and synthetic tenants in production, and refuses any tenant before the environment is declared. Uploads are refused by a database trigger on a production deployment until intake validation exists (M3).
- **Files:** `ObjectStore` interface; the local backend builds keys from `(tenant UUID, object UUID)` only (never a caller-supplied path), 0700/0600 permissions, write-once, no symlinks. The database row (RLS) decides access before the store is touched; files are served as `application/octet-stream`, attachment, `nosniff`, with the SHA-256 re-checked on download. A private cloud bucket replaces the backend when hosting is chosen.
- **Rejected alternatives:** a BaaS with the database exposed to browsers (couples policy to a vendor and puts the database behind a public key, the opposite of the brief's least-privilege rule); Alembic or Django migrations (heavier than needed and hide the SQL a reviewer must read); per-tenant schemas or databases (operationally heavy for a small-firm pilot, and RLS tested against runtime roles gives the same boundary here); session cookies minted by this app (the brief asks for an established auth service).
- **Known limit (R26):** the database trusts the identity settings the API process writes. Arbitrary SQL execution inside the API would allow impersonation; the mitigations are bind-parameter-only SQL (enforced by a lint test over `src/api` and `src/mdb`), a login with no privileges of its own, and the requirement that a claimed identity still holds an active membership, MFA for admin and a valid session timestamp.

## ADR-008 Intake: quarantine first, a database-enforced state machine, a Postgres queue, ClamAV and a sandboxed parser

Status: **Accepted** for M3a (founder decisions of 12 Oct 2026: revised M3 scope with the split into M3a and M3b; ClamAV, fail closed; production uploads stay refused until hosting exists; retention and deletion move to M9 as a per-tenant setting with no default; supported files are PDF, PNG, JPEG and safe CSV). M3b (scoped client links, the mobile upload page, the evidence preview) is not built yet.

- **Receipt is not acceptance (brief invariant 1).** `POST /v1/tenants/{t}/jobs/{j}/uploads` authorises before reading a byte, enforces the size limit while streaming, writes the bytes to a separate **quarantine** directory and records an `uploads` row in one transaction, then answers `202` with the state. The API holds a write-only quarantine handle (`src/intake/quarantine.py`): it can deposit and withdraw, never read, and it never parses a file (a static test enforces both). Nothing can download a file until the worker releases a copy into `storage_objects`; staff lost the M2 right to insert there.
- **The state machine lives in the database** (migration 0005): created `quarantined`; then `clean` (with a released object in the same job, a detected type and a scan record), `rejected` (with a reason), `duplicate` (with the original) or `needs_attention` (with a reason); `clean`, `rejected` and `duplicate` are final; `needs_attention` goes back to `quarantined` only by an operator retry, or to `rejected`. Triggers and CHECKs enforce every transition and invariant whoever writes; uploads are never deleted; every change is audited. At most 20 live files per job (brief section 6), counted under a per-job lock.
- **Durable jobs without new infrastructure (brief section 5: a Postgres-backed queue).** One `intake_jobs` row per upload, created by a trigger in the upload's own transaction. Workers claim with `FOR UPDATE SKIP LOCKED` and a lease (definer function owned by the new NOLOGIN role `mda_queue`, which can read and write the queue table only), then work inside that one tenant under row-level security as the `Intake worker` service user. Every write is fenced on the lease. A crashed worker's lease expires and the job is claimed again; the released object's id is derived from the upload id, so a retry after a crash writes the same object and the final transaction records it once. Environmental failures back off exponentially; after `max_attempts` the upload is `needs_attention`, visible with a plain-English message. `python -m intake.ops` gives the operator health, retry and an orphan sweep.
- **Order of checks.** Replay (already decided: do nothing), same practice already has these bytes (`duplicate`, never compared across practices: invariant 5), quarantine bytes match the recorded hash, **malware scan first**, then validation in the sandbox. The scanner is ClamAV over its unix socket (INSTREAM; a 120-line client, no extra dependency). Only "OK" and "FOUND" are answers; anything else, or signatures older than 3 days, keeps the file quarantined (R32).
- **Validation by content, in a sandbox.** `src/intake/formats.py` decides PDF/PNG/JPEG/CSV by signature and structure only, refuses archives, Office/OLE, executables and scripts, encrypted PDFs, active PDF content (raw name scan plus a structural walk through compressed object streams), polyglots and anything over 20 MB / 20 pages / 40 megapixels; CSV must be rectangular UTF-8 within 5 MB, 100,000 rows and 200 columns. It runs only in `src/intake/sandbox.py`: a `python -I` child that limits its own memory, CPU, file size and descriptors, enters an empty network namespace, loads its parser code and then drops to `nobody` before reading input (so neither the code, the virtualenv, the quarantine nor the store needs to be readable by the parser), with an empty environment and a wall-clock kill (R33). The worker refuses to start unless a self-test of known files through the sandbox gives the right verdicts. Limit hits and parser crashes refuse the file (`too_complex`); a sandbox that cannot run is an environmental failure (retry, fail closed).
- **Safe CSV.** A released CSV has every formula-like cell neutralised with a leading apostrophe; plain numbers (`-12.50`) stay numbers (R35); a CSV with nothing to neutralise is released byte-for-byte; the original stays in quarantine.
- **Rejected alternatives:** a separate queue service (Redis, RabbitMQ, Celery): more infrastructure than a small-firm pilot needs, and two sources of truth for an upload's state; scanning or parsing in the API process: the API would hold untrusted bytes in a privileged process; `python-magic`/libmagic for type detection: a broad guesser where an explicit four-type allowlist is simpler to reason about and test; a paid or cloud scanning API: excluded by the no-paid-resources rule and it would send client files to another processor; an unmaintained clamd Python library: a small, tested client is less surface.
- **Known limits:** R32 (signature scanning), R33 (process isolation is not a VM), R34 (heuristic active-content and polyglot detection), R35 (numbers in CSV). The quarantine and object store are local directories until hosting is chosen (R27). The evaluation pre-flight shares the PNG/JPEG/PDF checks but is not an intake path (R25).

## ADR-009 Client upload links, the accessible upload page, and sandboxed evidence previews

Status: **Accepted** for M3b (founder decisions of 12 Oct 2026: links expire after 14 days by default and 30 at most, allow up to the job's remaining capacity (at most 20 files), and their token is shown once; an optional per-link access code, sent separately, stored hashed, locked after 5 wrong tries; the page shows the practice name and the requested period only; previews are rendered at release time in the worker; Playwright (dev only) and a pinned, committed axe-core for the accessibility checks).

- **The link is the credential, and the database decides.** A link is a 256-bit random token (`secrets.token_urlsafe(32)`) in the URL path (never a query string, so it is not in a form-action or a Referer: the page also sends `Referrer-Policy: no-referrer` via its meta tag); only its SHA-256 is stored (`upload_links.token_hash`), and staff cannot read the hash back (column grants). A client request connects as `mda_authenticator` and does `SET LOCAL ROLE mda_link`, a NOLOGIN role with **no table privilege at all**: it can only execute four definer functions owned by `mda_linkdef` (`link_view`, `link_unlock`, `link_add_upload`, `link_status`), which resolve the token, check expiry, revocation, the lockout and the caps under a row lock, scope the transaction to the link's tenant and sign it as the `Client via upload link` service user. Unknown, expired and revoked links get the same answer and the same page. Revocation is final and the counters only go up (trigger); links are refused on a production deployment, like uploads.
- **Limits from the brief and the founder.** Expiry 1 to 30 days (default 14), enforced by a CHECK; `max_files` defaults to the job's remaining capacity and may not exceed it (trigger, `54000`); the per-job 20-file limit from M3a still holds underneath. Per request: 20 MB per file, 10 files and 100 MB per send, at most 8 multipart headers per part of at most 1 KB each, all enforced **while the body streams in** (`python_multipart`'s streaming parser), never after buffering. Each file is recorded and quarantined as soon as it has arrived, so a later problem in the same send does not lose the earlier files; the page says which arrived.
- **The access code.** Optional per link: 8 characters from an alphabet without look-alikes (no 0/O, 1/I/L), shown to staff once next to the link, to be sent by a separate channel; stored as SHA-256 of a 16-byte salt and the code. A correct code creates a one-hour browser session: a random value in an `HttpOnly`, `Secure`, `SameSite=Strict` cookie scoped to the link's path, stored hashed (`link_sessions`). Guesses are serialised per link, so five wrong ones lock it exactly, even in a burst; a locked link stays locked (staff send a new one). A 256-bit token is not guessable; the code protects against a forwarded or overheard link, not against guessing tokens.
- **The page.** Server-rendered by FastAPI with Jinja2 (autoescape on), no JavaScript, no third-party asset, one local stylesheet, CSP `default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'` (no `script-src`), `noindex`. It shows the practice name and the period, never the client name or the job title (the link functions cannot even read the job title: column grants). Labels, hints, an error summary that links to the field, states in words (never colour alone), visible focus, 390 px without sideways scrolling, and the whole flow works with JavaScript off. Checked in real Chromium with a pinned axe-core 4.10.3 (committed under `tests/vendor/`, its SHA-256 checked before injection; MPL-2.0 licence alongside): zero serious or critical findings is the gate.
- **Previews at release time, in the sandbox.** After a file passes validation, the worker renders previews from the **released** bytes in the same sandbox as the parser (`src/intake/preview.py`, with a larger memory and time budget): PDF pages through PDFium (`pypdfium2`, forms never initialised, at most 20 pages, long side at most 1600 px), images decoded and re-encoded by Pillow (EXIF orientation applied, all metadata and trailing data dropped), CSV as the first 50 rows and 50 columns of neutralised cells (JSON). Output is always fresh PNG or parsed cells; the parent re-checks the kind, the dimensions and the PNG signature. Preview objects are written under ids derived from the upload id and recorded in the same fenced transaction as the clean decision, so a crash and a retry converge on one set (the bytes already stored are kept). **A preview never holds a file back:** if the sandbox is down, the render fails or exhausts its limits, or the store write fails, the upload is still clean with `preview_status = 'unavailable'` and a reason.
- **Previews are for staff only.** `GET /v1/tenants/{t}/uploads/{u}/previews` lists them; `.../previews/{page}` serves one inline as `image/png` (or JSON rows) with `X-Content-Type-Options: nosniff`, CSP `default-src 'none'; sandbox` and `no-store`, after re-checking the stored hash; every view is audited (`audit_preview`, owned by `mda_audit`, refuses a page that does not exist in the caller's tenant). Row-level security keeps previews in their tenant. Clients never see previews; the original PDF is never sent to a browser for viewing.
- **Logs.** The client routes never log the token; uvicorn must run with `--no-access-log` (the token is in the path); a reverse proxy in front must not log paths under `/u/` either (R38).
- **Rejected alternatives:** a React or other client-side page: a build step and JavaScript the page does not need, and a larger attack surface; signed URLs without a database row: no revocation, no cap, no lockout; the token in a query string: logged and sent in Referer more often; rendering previews on demand in the API: untrusted bytes in the API process and a slower first view; `pdf.js` in the staff browser: it would send the original PDF to the browser; a hosted accessibility service: paid and sends the page out; axe-core from a CDN at test time: unpinned and online.
- **Known limits:** R36 (anyone holding an active link can send files to that job until it expires, fills or is revoked), R37 (previews are rendered by native code, PDFium and Pillow, inside the process sandbox of R33), R38 (the token is in the URL path: proxies and browser history can keep it), R33 and R27 still apply.

## Open decisions for the founder

| Decision | Needed by | Default if unanswered |
|---|---|---|
| First supported workflow and pilot sponsor (VAT quarterly pack proposed) | M10; shapes M5 templates | VAT quarterly pack, three synthetic clients |
| Hosting region, **identity provider** (issuer of the JWTs), approved subprocessors. Database and token approach decided in ADR-007 (portable Postgres + JWT) | Before any real document; IdP before M6 (UI sign-in) | Developer-run local IdP for demos; no real staff accounts |
| UI stack: server-rendered vs React; Django spike | M6 (spike at M2) | Server-rendered |
| Paid model policy, per-job and monthly cost cap | M4 | Synthetic-only on free tiers |
| Review-only vs separately authorised live sending, sending account | M7 | Review-only (copy/export) |
| Product name and spelling | any customer-facing copy | Keep "Missing-Docs Agent" as a provisional name |
| Data-processing terms, transfer assessment, retention | before any real document | Real uploads stay disabled (production refuses uploads, ADR-008); retention is a per-tenant setting with no default, built in M9 |
| Pinned Gemini model ID for the first live dev-set run | Before that run | Founder names it; no run until then |

## Decided at M1 review (12 Oct 2026)

- First live evaluation: free-tier Gemini, dev set only, never held-out, key from the environment only.
- Cost stays "not computed" for now; no prices are assumed.
- Label review: the founder reviews, a second person spot-checks a sample. Ambiguous dates are "unclear" and are never auto-completed (same tri-state as the product).
- The 0.6 auto-accept floor stays provisional, may be tuned on dev only, and held-out runs cannot override it.

## Decided at M2 start (12 Oct 2026)

- Database and authentication approach: **portable PostgreSQL with externally issued JWTs, no vendor commitment** (ADR-007). Object storage: a local store behind an interface for now; a private bucket once hosting is chosen.
- Still open: the identity provider that issues tokens, the hosting region and the subprocessor list. M2 works with any provider that can issue RS256/ES256 tokens with the claim contract in `src/api/auth.py`.

## Decided at M3 start (12 Oct 2026)

- M3 scope re-grounded on the committed brief (`docs/MASTER_BUILD_BRIEF.txt`): scoped links, durable processing jobs, an accessible mobile upload page, an evidence preview, 20 files per job and a network-less parser sandbox are in; retention and deletion move to M9.
- Split: **M3a** = validation, quarantine, scanning, the sandbox, the state machine, durable jobs and the fault tests; **M3b** = scoped links, the mobile upload page (minimal server-rendered FastAPI page, no React, no build step) and the preview (raster render of PNG/JPEG and PDF pages inside the sandbox with pypdfium2).
- ClamAV approved, fail closed. Production uploads stay refused through M3, until hosting exists.
- Supported files: PDF, PNG, JPEG and safe CSV (formula cells neutralised, size-capped). Retention: no default; the pilot practice sets it.
