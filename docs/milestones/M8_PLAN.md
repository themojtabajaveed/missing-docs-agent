# M8 plan: Gmail as the real mail provider for the send path

Status: **PLAN ONLY (revised 13 Oct 2026 with the reviewer's addendum: options B and C, section 1b). Awaiting the reviewer's approval. No code is written until it is approved.**

The reviewer asked for this on 13 Oct 2026. The reviewer's hard constraints, which bind everything below:
- **No credentials in chat.** A secure vault flow supplies any credential. This plan states exactly what is needed and when (section 5).
- **The first real send goes only to the founder's own address,** and only after the founder approves that exact test (section 8).
- **Nothing paid, nothing published, and nothing sent externally** without the founder's explicit approval.
- **No merges** without the reviewer's approval of this plan and of the PR.

What already exists and does not change:
- **M6:** an approval binds the message hash, recipient and checklist version, and goes stale on any change.
- **M7, the gates:** a send intent needs a valid approval, the client's current address and an allowlisted recipient. There is one intent per approval (enforced by the database). The dispatcher re-checks everything under the job's checklist lock before each send.
- **M7, the dispatch mechanics:** the idempotency key is the intent id. An unknown outcome is reconciled, never blindly resent. M7's loopback transport and its 20 dispatch and race tests are kept unchanged.

## 1. Provider choice

| | **Gmail API with OAuth 2.0** (recommended) | SMTP with an app password |
|---|---|---|
| Credential | An OAuth client plus a refresh token for one scope, `gmail.send`. It can only send; it cannot read, search or delete mail. Revocable at any time from the Google account's security page without changing the password. | An app password: a 16-character password with **full IMAP and SMTP access to the whole mailbox**. It needs 2-Step Verification and is not available on every account (Advanced Protection, some Workspace policies). |
| Least privilege | Yes: send-only. | No: an app password that leaks gives read access to every email in the account. |
| What a send returns | A Gmail message id: a durable receipt we can store as `provider_message_id`. | Only an SMTP `250 OK` with a queue id. |
| Reconciling an unknown outcome | Possible: we set our own `Message-ID` header from the intent id, so a later read-only lookup can find it (decision D3). | Only by logging in over IMAP with the same all-access password. |
| Header and CRLF safety | We build the MIME message ourselves, either way. | The same. |
| Cost | Free. A Google Cloud project with the Gmail API enabled costs nothing; there is no billing account. | Free. |
| Dependencies | `httpx` (already used). We call the REST endpoints directly and add no Google SDK. | `smtplib` (stdlib), which the M6 no-send test bans today. |

**Recommendation: the Gmail API with OAuth and the `gmail.send` scope only.** It is the least-privilege option, it gives a real receipt id, and it can be revoked without touching the account password. SMTP with an app password would hand this system the keys to the founder's whole mailbox for the sake of sending one message.

What Gmail does **not** give us, whichever route is chosen:
- **No idempotency key.** Gmail does not deduplicate. M7's provider-side duplicate guard does not exist here, so our own guards (one intent per approval, the lease, the fence, reconcile-before-resend) carry the whole load.
- **No delivery webhooks.** A Gmail send ends at `accepted` ("handed to Gmail"). It never reaches `delivered`.
- **Bounces arrive as inbound mail** from `mailer-daemon`, which only a read scope could see. M8 does not read mail. R47 (a bounce is only a status) stays open, and for Gmail sends a bounce is not even a status.

## 1b. Three ways to get an approved chase out (reviewer's addendum, 13 Oct 2026)

Sections 2–8 describe option **A**. Options **B** and **C** were added at the reviewer's request. All three keep the M6 approval rules unchanged: an approval binds the message hash, recipient and checklist version, and goes stale on any change.

| | **A. One central Gmail (sections 2–8)** | **B. Per-accountant mailbox connection** | **C. "Open in Gmail" compose link, plus `mailto:`** |
|---|---|---|---|
| What happens | The dispatcher sends from one configured Gmail account (in M8, the founder's, and only to the founder). | Each staff user connects their own Gmail (OAuth, `gmail.send`) or Outlook (Microsoft Graph, `Mail.Send`, delegated). A chase sends from the approver's own address. | The approved draft gets two buttons: **Open in Gmail** (a `mail.google.com` compose URL with `to`, `su` and `body` filled in) and **Open in mail app** (`mailto:`). The accountant reads it in their own mail client and clicks Send. |
| Who presses Send | The system | The system, as the accountant | **The accountant** |
| Credentials we hold | One OAuth client, plus one refresh token in the vault | One OAuth client per provider, plus **one refresh token per connected user**, stored encrypted in the database (envelope encryption with a key from the vault). The largest secret surface of the three. | **None** |

### How each option fits the M6 and M7 locks

**A: central Gmail.** Every M7 lock applies, plus the section 2–4 additions: the transport-change check, the self-only rule, the live allowlist and the daily cap.

**B: per-accountant connection.** Every M7 lock applies, plus these:
- **Sender binding.** The approval binds the sending mailbox (`from` = the approver's connected address). The database's message hash becomes `from \n to \n subject \n body`, so approving as one person and sending from another's mailbox is impossible.
- **Staleness.** The intent goes stale if:
  - the approver's membership is revoked (as in M6);
  - their mailbox is disconnected;
  - their token is revoked at Google or Microsoft (detected at dispatch as `credential_rejected`, which cancels the send rather than failing over to someone else's mailbox).
- **Unchanged.** One intent per approval and the re-check under lock stay as they are.
- **The allowlist must become real policy.** Recipients are real client addresses, so a sandbox allowlist no longer fits. It would become a **verified client contact** rule: the address was entered and confirmed by an admin, it equals the client's contact on file, and it is never taken from a document. That rule is a separate decision.

**C: compose link and `mailto:`.**
- **This is M6's export with one click.** The links are built only by the export path, which already refuses unless the approval is valid, records a `draft_exports` row bound to the decision and the message hash, and audits it. A stale approval gets no link.
- **The allowlist does not apply.** The system never sends, so there is nothing to gate. The recipient is filled in from the approved recipient, which is the client's own contact address.
- **What the system cannot enforce: the last mile.**
  - The accountant can edit the recipient, subject or body in Gmail before sending, or add CC and BCC.
  - They can click twice, or send it twice.
  - "One message per approval" then holds only for **what we hand over** (one export per approval is tracked, and re-opening the link is logged), **not for what is sent**.
  - The screen says so: "You are sending this yourself. Send it unchanged, once."

### What each option can and cannot track

| | A | B | C |
|---|---|---|---|
| Handed to the provider | Yes: Gmail returns a message id | **Gmail:** yes, a message id. **Outlook:** Graph `sendMail` returns `202` with **no message id**. Getting one needs create-draft-then-send, which needs `Mail.ReadWrite`, a much broader permission. | No |
| Sent | No: Gmail sends have no delivery webhook | Same as A | **Unknown to the system.** Only the accountant's own word: an "I've sent it" button (audited, with their identity and time) moves the draft to `sent_by_staff` |
| Delivered, bounced or read | No, no and no (bounces land in that mailbox's inbox) | No, no and no | No, no and no |
| Sent exactly as approved | Yes: we send the approved bytes | Yes | **No.** It can be edited after hand-off. |
| Unknown after a timeout | Human resolution (D3) | Human resolution. The accountant checks their own Sent folder. | Not applicable |

### Google's and Microsoft's OAuth verification limits

These apply to B always, and to A beyond one person's own test.

- **`gmail.send` is a *sensitive* scope, not *restricted*.**
  - Moving the app to production for outside users needs Google's OAuth app verification: a verified domain homepage, a privacy policy, a justification for the scope and a demo video.
  - It does **not** need the paid third-party security assessment (CASA). CASA applies to restricted scopes such as `gmail.readonly`, `gmail.metadata`, `gmail.modify` and `gmail.compose`. Adding any one of them would make the whole app restricted.
- **Until the app is verified:**
  - **The 100-user cap:** at most 100 users can ever grant the scope, across the lifetime of the project. The cap cannot be reset.
  - **The warning:** users see an "unverified app" warning screen.
  - **Testing mode:** in "Testing" status, only listed test users can consent, and their **authorisations and refresh tokens expire 7 days after consent**. Every accountant would have to reconnect weekly.
- **Workspace practices:** a practice on Google Workspace could instead use an **Internal** app inside its own Workspace. That needs no Google verification, but each practice would need its own app (or a Workspace-wide deployment), which does not scale across firms.
- **Verification is public-facing** (a public homepage and privacy policy, submitted to Google), so under the standing rules it needs the founder's explicit approval.
- **Outlook (B only):** a multi-tenant app requesting `Mail.Send` needs Microsoft **publisher verification** before users in other organisations can consent. That needs a free Microsoft partner account. Many tenants also block user consent entirely, which leaves the firm's IT admin to grant it.
- **C needs none of this.** No OAuth, no verification and no cap.

Sources (checked 13 Oct 2026):
- [Google Cloud Help: Manage app audience](https://support.google.com/cloud/answer/15549945) (test users, the 7-day expiry, the 100-user cap);
- the [Gmail API scopes reference](https://developers.google.com/workspace/gmail/api/auth/scopes) (scope tiers; corroborated by third-party guides such as [EmailEngine](https://learn.emailengine.app/docs/accounts/gmail/gmail-api-scopes) and [Nylas](https://developer.nylas.com/docs/cookbook/use-cases/build/google-oauth-scopes/));
- the Gmail compose URL parameters, which are **not officially documented by Google** ([community write-up](https://til.simonwillison.net/google/gmail-compose-url)).

**Re-verify all of these at build time, because the policies change.**

### Practical limits of option C

- **The Gmail compose URL is undocumented.** Its parameters (`view=cm&fs=1&to=…&su=…&body=…`, or `tf=cm`) are not a Google API. They work in desktop browsers today and could change without notice. Mobile web reportedly ignores them, and a pre-filled body suppresses the user's Gmail signature.
- **`mailto:` length:** long bodies can be truncated by some mail clients or browsers. The button falls back to "Copy text", the M6 export, when the encoded link is over about 1,800 characters (this will be tested).
- **The body is in a URL.** It lands in browser history and, for the Gmail link, is sent to Google as a URL. That is acceptable for synthetic data. **For real client data it is a privacy decision.** `mailto:` stays on the device.
- **Which account:** the Gmail link opens in whichever Google account the browser is signed into. If that is the wrong account, the From address is wrong. A small `authuser=` hint helps, but nothing enforces it.

### Recommendation

**Build C first, in M8, then A's single self-test. Plan B for the pilot.**
1. **C is the safest way to send real chases.** It needs no credentials, no verification, nothing paid and nothing public. Mail goes from the accountant's own address, which is what clients expect. It is honest about tracking ("you sent it; you told us"). It reuses M6's export lock directly. It is small: two buttons, an "I've sent it" attestation, and tests.
2. **A, as in sections 2–8, is the technical proof.** One send to the founder's own address, approved hash by hash, proves the Gmail API adapter. B then reuses that adapter with a per-user token instead of a vault token.
3. **B is the real product,** because it is automatic and still sends from the accountant's own mailbox. But it needs Google verification (public-facing, so it needs the founder's approval), per-user token storage, and for Outlook, Microsoft publisher verification. It belongs in its own milestone, once the founder decides to go through verification.

## 2. How live sending fits the existing locks (option A)

Nothing in the approval, allowlist or one-intent-per-approval path is loosened. Gmail is added as a second transport behind the same dispatcher.

1. **Creating an intent.** `POST /drafts/{id}/send-intents` stays exactly as in M7: it checks that the approval is valid, that the hash and checklist version match, that the recipient is on the allowlist, and that sending is on.
   - New: the intent records the transport that was active when it was created (`fake` or `gmail`).
   - New: in `gmail` mode the API also refuses with `live_recipient_not_permitted` unless the recipient is on the **live allowlist** (section 4).
2. **Dispatch.** The dispatcher re-checks everything under the job's checklist lock, exactly as in M7.
   - New: it cancels with `stale_before_dispatch:transport_changed` if the intent's transport differs from the current mode. An intent queued under `fake` is never sent through Gmail, and the reverse is also true.
   - New: it re-checks the live allowlist and the daily live cap (section 4).
3. **The call.**
   - The lease is committed before the call.
   - The Gmail call happens outside any transaction, with a deterministic `Message-ID: <{intent_id}@mda.invalid>` header.
   - The answer is recorded only while the worker still holds the lease (the M7 fence).
4. **Outcomes.**

   | Gmail answer | Intent becomes |
   |---|---|
   | `200` with an id | `accepted`, with the Gmail id recorded |
   | `429` or `5xx` | `queued`, retried after the wait, as in M7 |
   | `400` (a malformed message) | `failed` (permanent) |
   | `401` or `403`, or the token refresh fails | `failed: credential_rejected`, escalated |
   | Timeout or reset after the request was sent | `unknown` |
5. **Reconciling `unknown` (decision D3).**
   - **With `gmail.send` only** (recommended for the first slice), the system cannot look anything up. `unknown` therefore stays `unknown`, and is **never** sent again automatically.
   - The screen says "Gmail may have sent this. Check the Sent folder."
   - An admin with MFA records what they found through a new endpoint, `POST /send-intents/{id}/resolution` with `{found_in_sent: true|false, reason}`. It is audited.
   - "Not found" re-queues the intent under the same intent id. "Found" marks it `accepted` with no Gmail id, and the reason is recorded.
   - The same applies to a worker that died mid-call (an expired lease).
6. **One message per approval, end to end.** This rests on:
   - the database's `UNIQUE (tenant_id, decision_id)`;
   - the lease and fence;
   - no automatic resend from `unknown`;
   - an audited human resolution.

   This is stricter than M7, because Gmail has no dedupe.

## 3. Modes: loopback stays the default; Gmail is strictly opt-in

| `MDA_SEND_MODE` | Behaviour |
|---|---|
| unset or `off` (**default**) | Review-only. The send-intent endpoint answers 409 `sending_disabled`. Export is the way out. |
| `fake` | The M7 loopback transport. Tests and the demo only. |
| `gmail` | **Live.** Refused at start-up unless **all** of these hold:<br>• `MDA_GMAIL_LIVE_CONFIRM=I-UNDERSTAND-THIS-SENDS-REAL-EMAIL` is set<br>• the four Gmail credentials are present (section 5)<br>• the live allowlist is non-empty<br>• `MDA_LIVE_DAILY_CAP` is set (default 1) |

- The Gmail adapter's endpoints are **pinned in code** to `https://gmail.googleapis.com` and `https://oauth2.googleapis.com/token`.
  - Tests reach the fake Gmail server through a separate test-only class that subclasses the adapter. It is never reachable from configuration.
  - So no setting can point live credentials at an arbitrary host, and no setting can make the fake look live.
- Only the **dispatcher process** reads the Gmail credentials. The API process never does: it only needs to know the mode.
- `gmail` mode is never set in `make` targets, in tests or in `scripts/demo.py`. A test asserts that `demo.py` refuses to start if `MDA_SEND_MODE=gmail`.

## 4. The live allowlist and caps

- **The live allowlist** is new: a column `live` on `send_allowlist`, set by an admin with MFA. It is audited and revoke-only, like the rest of the allowlist.
  - It applies to `gmail` intents in addition to the ordinary allowlist.
  - For M8 it holds **exactly one address: the founder's own**, and the code enforces a **self-only rule**: in `gmail` mode the recipient must also equal `MDA_GMAIL_SENDER`.
  - Lifting the self-only rule to reach any other recipient is a later, separately approved change (decision D5).
- **Daily cap:** `MDA_LIVE_DAILY_CAP` (default 1) limits Gmail sends per UTC day across the whole deployment. It is counted in the database under the same lock. Over the cap, the intent is deferred to the next day, never dropped.
- **Synthetic content only:** a live send's body must come from a job whose client is in the synthetic seed set. Real-client data is out of scope until R-series privacy decisions are made.

## 5. Credentials: exactly what is needed, where they live, and when

**Nothing is needed until step 6 of the build order.** Steps 1 to 5 run entirely against fakes.

| Name | What it is | Who creates it | Where it lives |
|---|---|---|---|
| `MDA_GMAIL_CLIENT_ID` | OAuth client id ("Desktop app" type) from a Google Cloud project the founder owns, with the Gmail API enabled. The OAuth consent screen is in "Testing" mode with only the founder as a test user. | The founder, in Google Cloud Console (free; no billing account) | Vault, then the dispatcher's environment |
| `MDA_GMAIL_CLIENT_SECRET` | That client's secret | The same | The same |
| `MDA_GMAIL_REFRESH_TOKEN` | A refresh token for scope `https://www.googleapis.com/auth/gmail.send` only | The founder, by running `python -m dispatch.gmail_consent` **on their own machine**. It opens Google's consent page in their browser and writes the token straight into the vault or env file named on the command line. It never prints the token. | The same |
| `MDA_GMAIL_SENDER` | The founder's Gmail address: both the From address and, for M8, the only permitted recipient | The founder | The same (it is not secret, but it is kept out of the repo) |

Rules:
- **Never in the repository, the database, logs, evidence, the API process, or chat.**
- The adapter keeps the short-lived access token in memory only.
- Error messages name the variable, never its value.
- The M2 static guard and a new test check that no `MDA_GMAIL_*` value can reach a log line or an evidence file.
- **Testing-mode tokens expire after 7 days.** A Google OAuth app in "Testing" status issues refresh tokens that expire after seven days. That is fine for one test, and it is a feature for M8. Longer-lived use needs a Workspace "Internal" app or a verified app (decision D4).
- **After the test,** the founder can revoke the grant at myaccount.google.com → Security → Third-party access. The runbook in M8.md says so.

## 6. Tests with fakes (no network, no credentials)

- **`tests/fake_gmail.py`:** a loopback HTTP server that mimics the two Google endpoints.
  - `POST /token`: refresh-token grant. It returns an access token, can be scripted to return `invalid_grant`, and checks the client id and secret.
  - `POST /gmail/v1/users/me/messages/send` with `{raw}`: it decodes the base64url MIME, keeps messages in memory and returns `{id, threadId}`. It does **no** dedupe, like real Gmail, and can be scripted for 429, 5xx, 401, 403, 400, accept-then-drop and drop.
- **`make test-gmail`:**
  - **MIME:** exactly one `To`, equal to the approved recipient. `From` equals `MDA_GMAIL_SENDER`. Subject and body are byte-for-byte the approved message, and the hash of the approved recipient, subject and body is re-checked just before encoding. There is no CC or BCC.
  - **Header injection:** CR, LF and NUL in the subject or recipient are refused. UTF-8 subjects are encoded per RFC 2047.
  - The deterministic `Message-ID`.
  - Token refresh: a cached token and refresh on 401 (once). `invalid_grant` gives `failed: credential_rejected` and is escalated.
  - **Hosts:** the endpoint pin, so that no environment variable changes the hosts.
  - **Start-up guards:** start-up refusal for every missing piece of `gmail` mode; `demo.py` refuses `gmail`; the API process never reads `MDA_GMAIL_*`.
  - **Recipients:** self-only enforcement, the live allowlist, and the daily cap (concurrent dispatchers cannot exceed it).
  - **Transport changes:** a transport change between intent and dispatch cancels.
  - **Secrets:** no secret in any log, error or evidence (tested with marker values).
- **`make test-gmail-races`:** the M7 race set, re-run against the Gmail fake.
  - The key difference: with no provider dedupe, **every** crash-after-send and timeout-after-acceptance case must end in `unknown` and wait for a human. The tests assert that the fake received exactly one message in each case.
  - Then the resolution endpoint: "not found" re-queues and sends exactly once; "found" closes the intent without sending. Only an admin with MFA can resolve.
- **Negative check:** about 20 planted defects. Among them:
  - an automatic resend from `unknown`;
  - a dropped self-only check;
  - a cap off by one;
  - the host pin made configurable;
  - a `Bcc` header;
  - a logged token;
  - a dropped transport-change check.
- **`make verify-m8`:** junit floors, the planted-defect check, M0–M7 regressions, and a scan of all evidence for credential-shaped strings and marker values.

## 7. Data and code changes (after approval)

- **Migration `0011_gmail`:**
  - widen `send_intents.transport` to `('fake','gmail')`;
  - add `send_allowlist.live boolean NOT NULL DEFAULT false` (the guard allows setting it only on an active entry, by an admin);
  - add `send_resolutions`: append-only; one per unknown episode; admin only; with a reason;
  - extend the state machine guard to allow `unknown → accepted` and `unknown → queued` **only** with a matching resolution row;
  - add a daily-cap counter, read under the lock.
- **`src/dispatch/gmail.py`:** the adapter (MIME build, token refresh, send, outcome classification).
- **`src/dispatch/gmail_consent.py`:** the founder-run consent helper (a loopback redirect, PKCE, and a write to the named file; it prints nothing secret).
- **Dispatcher:** transport selection, the transport-change check, the self-only rule and cap, and no automatic reconciliation for Gmail.
- **API:** the live allowlist flag, the resolution endpoint, and the new refusal reasons.
- **Screen:** "Gmail may have sent this. Check the Sent folder" and the admin's resolution form. The "send" button reads "Send for real through Gmail" in `gmail` mode.
- **Docs:** ADR-014, M8.md (with a runbook covering consent, the vault, the live test, and revoking), STATUS, and risks: R46 updated, plus new risks for the 7-day token, no bounces, and the mailbox's reputation.

## 8. The first real send (needs the founder's explicit approval of that exact test)

All of this happens only after every fake test, the negative check and the regressions pass, and after the founder has put the four credentials in the vault.

1. **Preview.** `python scripts/gmail_live_test.py preview` builds a throwaway database with the synthetic Fenwick Bakery VAT job and runs it to an approved draft.
   - The recipient and the client contact are both set to `MDA_GMAIL_SENDER`, and that address is allowlisted and live-allowlisted.
   - It prints the exact From, To, Subject, body and `message_sha256`, with a subject prefix `[MDA TEST - synthetic]`. It does **not** contact Google.
2. **Approval.** I post that preview to the founder and stop. The founder approves **that hash**.
3. **Send.** `python scripts/gmail_live_test.py send --confirm <message_sha256>` sends only if the rebuilt message has that hash, with `MDA_LIVE_DAILY_CAP=1`.
   - It records the Gmail message id and nothing else: no token and no response body.
   - It writes `artifacts/milestones/M8/live_test.json`: the hash, the Gmail id, the time and the outcome.
4. **Check.** The founder confirms that the message is in their inbox and Sent folder. That confirmation goes into the M8 evidence as a human acceptance step.
5. **Failures.** If anything fails, there is no retry without a new approval. An `unknown` result is resolved by the founder checking Sent.

Where the live test runs:
- This cloud container can reach `gmail.googleapis.com` today, so the send can run here **if** the vault can inject the variables into this session's environment (decision D2).
- Otherwise it runs on the founder's machine with the same script.
- I will not run it, or contact Google at all, before the approval in step 2.

## 9. Open decisions for the reviewer and the founder

| # | Decision | Recommendation |
|---|---|---|
| D0 | Which way out: A (central Gmail), B (per-accountant mailbox), C (compose link and `mailto:`) | **C now plus A's one self-test in M8. B in its own milestone after the founder decides on Google verification (and Microsoft publisher verification for Outlook).** See section 1b. |
| D1 | For A and B: Gmail API with OAuth, or SMTP with an app password | **Gmail API, OAuth, `gmail.send` only.** It is least privilege, revocable and gives a receipt id. An app password exposes the whole mailbox. |
| D2 | Where the live test runs, and how the vault delivers the four values | **This session, if the vault can set environment variables here without them passing through chat.** Otherwise the founder's machine. Either way, only the dispatcher reads them. |
| D3 | How `unknown` is reconciled for Gmail | **Human resolution, with send-only scope.** An admin checks Sent and records what they found; the system never resends automatically. Adding the `gmail.metadata` read scope would allow an automatic `Message-ID` lookup, but Google lists that scope as restricted and it can read every header in the mailbox. Not worth it for one controlled test. Revisit at pilot scale. |
| D4 | The OAuth app type | **"Testing" status with the founder as the only test user.** It is free and needs no Google verification, and its 7-day refresh-token expiry is a safety net. A Workspace "Internal" app is the next step if the practice uses Workspace. |
| D5 | Recipients beyond the founder's address | **Out of M8.** The self-only rule is enforced in code. Real recipients need a separate approval, plus privacy decisions about real-client data. |
| D6 | Daily cap | **1 for the test**, configurable, and enforced in the database under the lock. |
| D7 | Bounces | **Out of M8** (they would need a read scope). R47 stays open, and the runbook says a Gmail bounce lands in the founder's inbox. |
| D9 | Option C: the privacy of the body in a Gmail URL, for real client data | **Synthetic data only in M8.** Before real data, the founder decides whether the Gmail link is allowed or only `mailto:` and copy. |
| D10 | Option C: is "I've sent it" required? | **Optional but prompted.** Without it the draft stays `exported` and never shows as sent. |
| D8 | Milestone numbering | Gmail becomes **M8**. The previously sketched "M8: reminders and stop-on-arrival" moves to M9. |

## 10. Build order (each step is tested before the next; steps 1–5 need no credentials and contact no Google service)

0. **Option C, with no credentials and no network:**
   - the compose-link and `mailto:` buttons on an approved draft, built only through the export lock;
   - the "I've sent it" attestation (`sent_by_staff`, audited);
   - the long-body fallback to copy;
   - tests: links only for a valid approval, exact encoding, CR/LF injection in the subject, a stale approval gets no link, and browser checks of the buttons.
1. Migration 0011 and its database tests.
2. The Gmail adapter, `tests/fake_gmail.py`, and the MIME, token and host-pin tests.
3. Dispatcher integration: transport selection, the self-only rule, the cap, and human resolution. Then the Gmail race tests.
4. API and screen changes; the M0–M7 regressions.
5. Evidence and docs: the negative check, `make verify-m8`, ADR-014, M8.md and the runbook. **Then a PR, which I do not merge without the reviewer's approval.**
6. **Credentials:** the founder runs the consent helper and puts the four values in the vault. The first moment any credential is needed.
7. **The live test:** the section 8 preview, then the founder's approval of that exact hash, then one send to the founder's own address, then the founder's confirmation.

## Not in M8

- Option B, per-accountant mailbox connection. It is planned for its own milestone after the verification decision.

- Any recipient other than the founder's own address.
- Reading mail, bounces, replies.
- Attachments, CC or BCC.
- Reminders (now M9).
- Any paid service.
- Any deployment.
