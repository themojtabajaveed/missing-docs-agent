# Continuous integration

`.github/workflows/ci.yml` runs on every push and every pull request. The pull request run tests the merge result, which the push run cannot. A newer push or pull request update cancels the run it supersedes. Nothing deploys, publishes or holds a write credential.

| Job | What fails it |
|---|---|
| **Lint, format, types, security** (Python 3.12) | Any **new** finding from ruff (lint), `ruff format` (format), mypy (types) or bandit (code security, medium severity and confidence and above), against the baselines below. Also any known vulnerability that `pip-audit` finds in a lockfile (`requirements-dev.lock`, `requirements.lock`, `requirements-public.txt`, `requirements-ci.lock`), and any lockfile that no longer matches the input it is compiled from. |
| **Tests** (Python 3.12 and 3.13) | Any failing or erroring test. The whole suite runs, as root, with PostgreSQL 16 server binaries, ClamAV with signatures under 3 days old, and Playwright's Chromium. Coverage of `src/` is measured on 3.12 and shown in the run summary; the reports are kept for 14 days. |

## Why the suite runs as root

The intake worker parses untrusted files in a sandbox. The sandbox moves the parser child into a new network namespace and drops it to `nobody` (`src/intake/sandbox.py`). The tests check both. Run as an ordinary user, the child keeps that user's rights, so it could read a quarantine that user owns. That is exactly what the sandbox tests rule out. Running the suite as root on the runner, as the product runs the worker, tests the real path.

## Baselines: pre-CI debt, counted and dated, to burn down

The code predates these tools, and the milestone negative checks (`scripts/m*_audit.py`) plant defects by matching exact source text. Reformatting the code, or fixing every old finding mechanically, would silently break hundreds of those patterns. So `scripts/ci_quality_gate.py` holds each tool to a committed baseline in `ci/baselines/`:

- **A new finding fails the run.** That includes any finding in a new file.
- **A baseline entry that no longer occurs also fails the run.** A fix must remove its entry, so between acceptances the baseline only shrinks.
- **Entries are only ever added by an explicit acceptance.** `--update` refuses new findings unless given `--accept "reason"`, and records each acceptance as a dated ledger line at the top of the baseline file: `+added -removed = total | reason`. The check fails if the entries and the ledger disagree, so a hand edit is caught. Every run prints how many pre-CI findings remain.
- **The baselines are debt, not a clean bill.** While any baseline has entries, the codebase is not clean under that gate. As of 2026-12-12: lint 1463, format 222 files, types 90, security 57 (all reviewed, below). Main held 1383, 203, 68 and 57 when the gate arrived; PRs #72, #73 and #74 added the rest, as their ledger lines record. On 2026-12-14 the security baseline reached 0: every one of its 57 entries was fixed in the code, none excused with `nosec`.
- **Entries ignore line numbers.** Each one is the file, the rule and the line of source (or the message), so an edit elsewhere in a file does not disturb it.

```
python scripts/ci_quality_gate.py lint        # or format, types, security: check, as CI does
python scripts/ci_quality_gate.py lint --update   # after fixing findings: rewrite the baseline, review the diff, commit it
python scripts/ci_quality_gate.py lint --update --accept "why"   # only to accept pre-CI findings, recorded in the ledger
```

Every security finding was reviewed before it was first recorded (57 at the start), and each was then fixed (2026-12-14):

- **36 SQL strings built with an f-string.** Each interpolated only a column-list constant (for example `CLIENT_COLS`), and every value was passed as a `%s` parameter. They are now composed with `psycopg2.sql` (`sql.SQL("SELECT {} FROM ...").format(sql.SQL(CLIENT_COLS))`), rendering the same text.
- **14 XML parses.** They read the repository's own JUnit reports, now with `defusedxml` (declared in `requirements-dev.txt`, where the audit scripts get their dependencies).
- **4 directory permissions of 0755.** None was needed: the sandbox child loads its code as root before it drops to `nobody`, and the test cluster's directory now belongs to `postgres` at 0700, so no other local user can reach its trust-authenticated socket.
- **A SHA-1 hash.** It spots duplicate documents, so it is now marked `usedforsecurity=False`.
- **A fixed temporary directory and a URL fetch.** The demo asks the platform for its temporary directory; the warm-up script's opener speaks only HTTP and HTTPS.

The rules themselves (`pyproject.toml`) are ruff's E4/E7/E9, F, W, B, C4, PLE, UP, RUF and I (import order), and mypy on `src/`. Two exceptions are deliberate:

- **The house style:** one-line `if x: return y`, `a; b` and named lambdas (E701, E702, E731).
- **FastAPI's `Depends(...)` default** (B008).

Tests may import pytest fixtures and the checklist builders with `*`.

## Dependencies

- **Hash-pinned tools:** every tool CI uses is pinned with hashes in `requirements-ci.lock`, which is compiled against `requirements-dev.lock` so shared packages stay at the versions the tests run on.
- **Security floors:** `requirements-security-floor.txt` holds the minimum versions that close known vulnerabilities, and the lockfiles are compiled with it. It was added when `pip-audit` first ran, finding advisories in pillow, pypdf, certifi and opentelemetry-api.
- **Dependabot** (`.github/dependabot.yml`) opens grouped weekly updates for pip and for GitHub Actions. It does not read the `.lock` files, so its pip pull requests fail the **Lockfiles match their inputs** check (`scripts/check_locks.py`) until the locks are recompiled on the branch with the commands in their headers; only then does a green run test the versions it proposes.

## Code scanning

CodeQL is not used. On a private repository it needs GitHub's paid Code Security product, and code scanning is not enabled here. bandit runs instead, in the security gate above.
