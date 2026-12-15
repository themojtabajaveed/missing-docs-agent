# Pilot discovery

Gate status: **demand is not validated.** Interviews completed: 0 of a minimum 5. Practitioner reviews of the proposed workflow: 0 of 2. Named pilot sponsor: none. Five interviews is a minimum learning gate, not statistical validation. Local synthetic engineering may continue while this gate is open; nothing here is evidence of customer demand.

## Interview guide

### Who to talk to
Owner-led UK accountancy or bookkeeping practices of roughly 2 to 10 staff with recurring bookkeeping or VAT clients, existing cloud accounting tools and a named person who runs operations. That size range is a targeting choice, not a market statistic. Cover the four roles separately: buyer (partner or owner), daily user (bookkeeper or accounts assistant), champion (practice manager or senior bookkeeper), and ask how their clients behave (the end client is not interviewed).

### Ground rules
- Ask for a redacted workflow or a described example. **Never ask for, accept or paste real client documents or client names** into this repo, a prompt or a chat.
- Ask permission before recording or quoting. Store notes without client identifiers.
- Do not pitch, demo prices, or promise features. No purchase, email to customers or sign-up on the operator's behalf without separate authorisation.
- Do not ask "would you use AI?". Ask about the last time it went wrong.

### Walkthrough (about 45 minutes)
1. **Last delayed job.** "Tell me about the last job that was late because a client's information was missing. Walk me through it from the first request to the day you finished." Capture who did what, how many chases, how long each took, what finally arrived and what was wrong with it.
2. **Current checklist.** "Show me, or describe, what you ask a client for on a quarterly VAT or bookkeeping job. Who decides it? Where does it live? How often does it change?"
3. **Current tool and setup.** "What do you use to request and track documents today? How is it configured? What does it do automatically? What did you try and drop?" Ask specifically what their existing tool cannot do, including its AI features, once it is fully configured.
4. **A real chase.** "Describe the last chase message you sent. What made you write it that way? What happened next?" Note channel (email, portal, text, phone), tone and who sends.
5. **Wrong or partial documents.** "How do you find out a file is for the wrong period, the wrong client or unreadable? How often? What do you do?" Probe duplicates, photos, multi-month statements, credit notes.
6. **Control and trust.** "What would have to be true before you let software contact a client on your behalf? Who must approve? What would you never automate?"
7. **Data and risk.** "Where may client files be stored and processed? What do your clients or insurer require? Who would you need to ask?"
8. **Buying.** "Who decides, who pays, and what happened the last time you bought a tool for the practice? What did it replace? What would make you say no?"
9. **Objections in their words.** Record them verbatim. Do not argue.

### Measures to ask for (keep separate, do not collapse into one "hours lost" number)
- Active staff touch-time per chase cycle and per job.
- Elapsed waiting time from first request to complete pack.
- Rework: files received but unusable, and re-requests caused by that.
- Late-job impact: deadlines missed or work compressed.
- Unnecessary chases (client had already sent it).

### Illustrative arithmetic only, not a market fact
100 clients x 2 chase cycles a month x 5 active minutes = 1,000 minutes, about 16.7 staff hours a month. At an assumed £25 loaded cost an hour, about £417 of labour; a measured 30% reduction would save about 5 hours, about £125, before software and review time. Replace every input with the practice's measured number. Freed time is not automatically extra revenue.

### Questions not to use
"Would you pay for an AI that chases clients?"; "Do you hate chasing?"; "Is this a big problem?"; any question that names our solution before they have described their own process.

## Evidence log

One row per conversation. Do not mark the gate passed until the rows, not our hopes, support it.

| # | Date | Role and practice size (no names) | Last delayed job captured | Current tool and what it cannot do | Top objection (verbatim) | Reviewed proposed workflow | Sponsor candidate | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | pending |
| 2 | | | | | | | | pending |
| 3 | | | | | | | | pending |
| 4 | | | | | | | | pending |
| 5 | | | | | | | | pending |

Gate rules:
- Needed: at least 5 relevant UK practitioners interviewed, at least 2 who reviewed the proposed workflow, and at least 1 named pilot sponsor.
- If nobody has an unmet problem after configuring existing software, pause product expansion and consider selling implementation help instead of a product.
- A thin or contradictory log stops real-data work; it does not stop local synthetic engineering.

## Existing-tool comparison

Source: the operator's master build brief v1.0 (11 Oct 2026), which cites each vendor's public page fetched that day. **Not re-verified for this document; no purchase or sign-up was made.** Prices are as displayed there, with currencies as displayed and no conversion; they can change and are not quotes. Feature descriptions are vendor claims, not hands-on benchmarks. A feature not mentioned is not proven absent.

| Tool | Closest overlap with this product | Displayed pricing (per the brief) | Caveat |
|---|---|---|---|
| Content Snare | Dedicated information requests, uploads, approvals, unlimited reminders | Basic US$35/month billed annually (US$42 monthly), 20 active requests, 2 users; higher tiers US$71 to US$143 | Direct competitor for collection and reminders |
| Financial Cents | Practice workflow, requests, client portal; page describes AI that reads uploads and checks them against the request, accounting period and client details | Solo US$19, Team US$49 per user, Scale US$69 per user (annual billing, per month); follow-ups from Scale | **Overlaps the proposed differentiation directly.** The page also mentions a 12-month agreement; confirm terms |
| Karbon | Integrated email, workflows, portal, document management; automatic reminders in higher tier | Team US$59 per user annual to Business US$89 annual (US$79 to US$99 monthly) | A practice suite; compete as a focused add-on if at all |
| Pixie | Flat firm fee, auto-reminders, client tasks, document portal | Numeric rates not exposed in the fetched text | Obtain a live quote; do not repeat older tier figures |
| Dext | Multi-channel capture, extraction, duplicate detection, missing-paperwork request feature | UK partner page: Solo £2.50 per client per month, minimum 5 clients, ex VAT; other tiers did not render reliably | Adjacent and overlapping; the £2.50 add-on figures are not the whole plan price |
| Hubdoc | Receipt and bill capture, extraction, Xero/QuickBooks sync | US$12 per month displayed | Bundles and partner entitlements need checking |
| BrightManager | Practice management, automated client communications, portals, deadline workflows | Page shows Essential £409.25 + VAT per user annually (2 to 12 users) and Advanced £57.85 + VAT monthly for a single user | Fetched layout mixed labels and rates; confirm by quote. A firm may already solve much of this by configuring it |
| Engager.app | UK practice suite, portal, automated emails, unlimited users | From £9 + VAT per month; example 250 clients at £89 + VAT per month | Shows low-cost suites already exist |
| Reveal | Independent trade report describes a beta that finds evidence in connected client inboxes and supplier portals | Not established | Direct AI-native competitor; do not copy broad inbox access without necessity and consent |

### What this means for positioning
- Reminder automation alone does not differentiate: at least Content Snare, Karbon, BrightManager and Engager list it.
- The positioning hypothesis is a supervised document-checking and chase workspace for small UK practices that keeps their existing accounting tools: see what arrived, why it may be wrong, what is still needed, and approve a precise request. The possible wedge is faster setup, clearer evidence and exception handling for one narrow workflow. **It is not a verified unique capability.**
- Before charging for differentiation, compare against Financial Cents' AI checks and against an existing Content Snare or BrightManager setup, using the practice's own configured workflow. Use free trials or recorded demos only, and only with the operator's go-ahead.
- Pilot fee and pricing are operator decisions after discovery; they are not inferred from the table above.

## Unmet-need hypotheses to test (not findings)

| Pain a practitioner may voice | Product response | Evidence to look for |
|---|---|---|
| "I cannot tell what is still missing." | Versioned request checklist per job and period with clear reasons | Can a user answer it in under a minute? |
| "They sent a file for the wrong period." | Extract candidates, keep source evidence, reviewer accepts or rejects | How often does it happen; any false-complete in the pilot |
| "I keep chasing something already received." | Receipt versus processing distinction, stale-draft invalidation | Unnecessary chases per job |
| "My client ignores long messages." | Short specific drafts, scoped upload link, stop and escalate to staff | Client response, with a cap on attempts |
| "AI may invent a requirement." | Practitioner rules decide; drafts use structured facts only | Unsupported requests: target zero |
| "We cannot risk another client's data leaking." | Tenant and job access controls, safe uploads, audited downloads | Tested isolation, not a landing-page claim |
| "Another system means more work." | CSV import/export, one inbox workflow | Onboarding and daily review time |
