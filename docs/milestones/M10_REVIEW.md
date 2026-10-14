# M10 independent review: the public DocsDue demo site

**Date:** 14 Oct 2026 (founder's instruction of 3:54 PM IST).

**Method:**
- The M10 branch at `7b1e625`, run as the real app under uvicorn on loopback TCP.
- Real requests: curl, raw sockets and httpx.
- A real **pgbouncer 1.22** in transaction-pooling mode in front of a throwaway PostgreSQL 16, standing in for a hosted pooled connection.
- Reading the code against the plan, the deploy checklist and the privacy notice.

Nothing was deployed. No real service was contacted.

**Fixes:** on branch `claude/magical-curie-j3415s-m10-review`, which targets the M10 branch, each with a test and a planted defect in `scripts/m10_audit.py`.

## Fixed (ranked by severity)

| # | Finding | Severity | Evidence before the fix | Fix | Test |
|---|---|---|---|---|---|
| 1 | **Every pilot request failed behind a transaction pooler.** `connect()` sent `options=-c statement_timeout=…`, which pgbouncer refuses ("unsupported startup parameter in options"). `docs/DEPLOY_DEMO.md` itself recommends Supabase's pooled connection string, so on the planned hosting the form would have answered "We could not save your request" every time, and `/readyz` would have reported unreachable. | High (for the planned deployment) | `store()` through pgbouncer: `FATAL: unsupported startup parameter in options: statement_timeout` | No startup options. `SET LOCAL statement_timeout = '5s'; SET LOCAL lock_timeout = '2s'` at the start of every transaction (store, readyz and the command line). Re-run through the same pgbouncer: stored. | `test_no_connection_sends_startup_options_a_pooler_would_refuse`, `tests/test_public_db.py::test_timeouts_are_set_inside_each_transaction` |
| 2 | **Host-steered, downgrading redirects.** Starlette's automatic `/x/` → `/x` redirect is absolute and built from the `Host` header. With `Host: evil.example`, `/demo/` answered `307 Location: http://evil.example/demo`. Behind Render's TLS proxy every such redirect would also be `http://`, a downgrade. | Medium | `curl -H 'Host: evil.example' /pilot/` → `location: http://evil.example/pilot` (also `/v1/me/`, `/demo/`, `/privacy/`, `/review/static/fonts/`) | `redirect_slashes=False`: a trailing slash is a plain 404. The only redirect left is the fixed, relative `/pilot/thanks`. | `test_a_trailing_slash_is_not_redirected_and_the_host_header_steers_nothing` |
| 3 | **A remote database could be reached without TLS.** With no `sslmode` in `DATABASE_URL`, libpq uses `prefer`, which silently falls back to plaintext, so the password could cross the internet in the clear. | Medium | `connect()` passed no `sslmode` | `sslmode=require` for any non-local host, unless the URL chooses an `sslmode` itself (`pilot.tls_mode`) | `test_a_database_across_a_network_always_uses_tls` (8 cases) |
| 4 | **`/readyz` opened a database connection on every call.** It is public and only per-address limited, so a spread-out flood could use up a free plan's connections. | Low–medium | One `psycopg2.connect` per request | At most one database check per 15 seconds; the result is reused | `test_readiness_checks_the_database_at_most_every_15_seconds` |
| 5 | **The privacy notice promised more than the code did.** It said an address is "counted in memory for up to an hour, and then forgotten", but the limiter kept idle addresses until a restart or until 20,000 others pushed them out. It also did not mention the web host's own access logs. | Low (truthfulness) | `Buckets` had no idle expiry | Addresses idle for an hour are pruned. The notice now says so, and mentions the host's short-lived access logs. | `test_an_address_is_forgotten_after_an_hour_without_requests` |

## Probed and holding (no change needed)

- **Methods:** OPTIONS, TRACE and PROPFIND → 405, with headers. HEAD works.
- **Malformed requests:** HTTP/0.9-style garbage → 400 (from uvicorn). A 70 KB header → refused (h11 limit).
- **Writes to the demo:** every write method on `/v1/*` → 403 "Demo only". `POST /pilot` with no database → 403, closed.
- **Rate limits:** 75 quick requests from one address gave 60 × 200 and 15 × 429, with `Retry-After`. `/healthz` is never limited.
- **Spoofing:** a spoofed `X-Forwarded-For` is ignored unless `MDA_TRUST_PROXY=1`. With it, only the last entry counts (tested).
- **Traversal and odd paths:** `..%2f`, `%2e%2e` and `//v1/me` → 404.
- **Host header:** a forged Host changes nothing else; no page or link uses the Host header.

## Not fixed (ranked)

| # | Finding | Severity | Why not fixed here | Suggested action |
|---|---|---|---|---|
| A | **Slow-request exhaustion.** uvicorn has no request-header timeout, and `limit_concurrency=100`, so about 100 slow connections could hold the instance. | Low–medium (unverified on Render) | Render's edge proxy is expected to buffer requests in front of the app; this cannot be checked without deploying (R53) | After the first deploy, test with a slow client. If it holds, nothing to do; if not, front the app with an edge that times out slow requests. |
| B | **Responses uvicorn generates itself** (its 400 for malformed HTTP, its 503 when over `limit_concurrency`) carry no security headers. | Low | They are produced before the app runs; the bodies are plain text with no content to frame or script | Accept, or put an edge in front that adds headers |
| C | **Shared office addresses share one limit** (120 pages a minute, burst 60). Ten people behind one NAT exploring at once could see "Too many requests". | Low | A trade-off with scraping protection; the limits are settings | If it happens, raise `pages_burst` and `pages_per_minute` |
| D | **The form token can be reused** for 2 hours (it is not single-use). | Low | Every reuse still meets the honeypot, the per-address limit and the site-wide caps; a single-use token needs server state | Accept (R55 covers the caps) |
| E | **A distributed flood can fill the daily cap** (50) and close the form for the day. | Low | Intended: the cap bounds storage and reading time | Edge rate limiting if it happens (R55) |
| F | **Kill switches need a restart.** `MDA_MAINTENANCE` and `DOCSDUE_PILOT_FORM` are read at start-up, so changing them on Render restarts the service. | Info | Documented in `docs/DEPLOY_DEMO.md` section 5 | None |
| G | **Rendering of `X-Forwarded-For` on Render** (that the visitor is the last entry) is from the plan, not observed. | Info | Needs a deploy (R53) | Check in the post-deploy checklist |

## Verification of the fixes

- `make test-public` (50) and `make test-public-db` (7) pass on the review branch.
- The browser tests (6) pass.
- The six new planted defects (`review: …`) are each caught by a named test, and the unmutated control passes.
- pgbouncer re-run: before the fix it was refused ("unsupported startup parameter"); after the fix the request was stored.
