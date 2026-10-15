# Legal risk notes: the public DocsDue site

**Date:** 14–15 Oct 2026 (session D, compliance pass).

> **These are drafts and engineering notes, not legal advice.** I am not a solicitor. Everything below is a question to put to a qualified UK solicitor before the pilot form opens or anything is sold. The legal pages on the site (`/privacy`, `/terms`, `/cookies`, `/refunds`, `/accessibility`) are drafts too; each says "Draft: not yet reviewed by a solicitor" until `LEGAL_REVIEWED` is set in `src/public/business.py`.

**What the pages are built on:**
- the business facts the operator gave, relayed by the orchestrator on 14 Oct 2026 and held in `src/public/business.py`;
- what the code actually does (`docs/compliance/COOKIES_AND_TRACKING.md`, `docs/compliance/ACCESSIBILITY_AUDIT.md`).

**How the sources were read:** primary legal sites (legislation.gov.uk, ico.org.uk, gov.uk, w3.org) were **blocked** from this environment (the proxy refused the connection, and the web-fetch tool could not resolve them). The legal points below therefore come from **web-search result summaries** of those pages and of law-firm commentary, as listed in [Sources](#sources). Each must be checked against the primary text. The WCAG wording is the exception: it was read verbatim from W3C data packaged on npm.

## 1. Business facts used, and the blanks to fill

**Used exactly as given:**

| Fact | Value | Where it appears |
|---|---|---|
| Business name | DocsDue (`product.NAME`) | Everywhere |
| Who runs it | "DocsDue, operated by Mojtaba Javeed Siddiqui": an individual / sole trader, **not a registered company** | Footer, privacy, terms |
| Public contact email | `mojtaba.javeed@gmail.com` (one constant: `CONTACT_EMAIL`) | Footer, every legal page |
| Public location | "Hyderabad, India", city and country only (`LOCATION`) | Footer, privacy, terms |
| Web hosting | Render, Frankfurt, Germany (EU) | Privacy, cookies |
| Database | Supabase, London, UK | Privacy, cookies |

**Blanks.** Each is `None` in `business.py`; it is shown nowhere, and a test fails if one is filled in.

| Blank | Status | Your decision |
|---|---|---|
| Postal / geographic address | Pending your answer | Whether to publish one, and which; see R3 and R4 |
| VAT number | None given; nothing is sold | Only if you register for VAT |
| UK representative (UK GDPR Art 27) | Unknown | See R2 |
| Company number, registered office | Not applicable: not a company | None, unless you incorporate |

**Not verified from the repository:**
- `render.yaml` asks for `region: frankfurt`, but nothing in the repository records Supabase's region; London is your statement. Check both dashboards before going live (`docs/DEPLOY_DEMO.md` now says to create the Supabase project in London).
- No phone number or other personal email is used anywhere.

## 2. Flagged risks (ranked)

| # | Risk | Why it matters | Suggested handling | Needs a solicitor? |
|---|---|---|---|---|
| **R1** | **Personal data accessed from India (international transfer)** | The operator reads and answers pilot requests from Hyderabad. Search results found **no UK adequacy regulations for India**; the UK–India trade agreement is not an adequacy decision. The ICO's January 2026 transfer guidance uses a three-step test (UK GDPR applies; you initiate the transfer; the receiver is a separate legal entity). How it applies to a non-UK controller reading its own data from a UK processor is **not clear from what I could read**. | The privacy notice discloses the fact plainly (India; no adequacy). Ask what mechanism, if any, is needed (for example an IDTA, or the analysis that no "restricted transfer" occurs), and whether the operator's own laptop and email need written safeguards. | **Yes** |
| **R2** | **UK GDPR territorial scope and a UK representative (Art 3(2), Art 27)** | A controller not established in the UK, offering services to people in the UK, may need a written UK representative. The Art 27(2) exemption is for processing that is *occasional* and low-risk; commentary reads its conditions as cumulative, and an always-on form may not count as "occasional". It is **also unknown where the business is "established"** (a UK sole trader registered with HMRC, or an Indian sole proprietorship). | Answer the establishment question first. If Art 27 applies, appoint a representative and name them in the privacy notice (`UK_REPRESENTATIVE`). | **Yes** |
| **R3** | **City-level address only ("Hyderabad, India")** | Acceptable for a free synthetic demo (your call). But: (a) the E-Commerce Regulations 2002 reg 6 asks an information society service provider for "the geographic address at which the service provider is established", and commentary says a PO box is not enough. Whether a free promotional site is an "information society service" was not answered by what I read. (b) Once anything is **sold to consumers**, the Consumer Contracts Regulations 2013 add their own trader-information duties, including an address. | Keep the city-level address for the demo. Decide on a full geographic address before selling, or sooner if the solicitor reads reg 6 as applying now. | Yes, on reg 6 |
| **R4** | **Business-name disclosure (Companies Act 2006 Part 41)** | A sole trader trading under a name other than their surname must disclose their name and an address for service on business letters, orders, invoices and receipts. Per commentary on the 2009 substitution of s.1201, it must be a UK address if there is a UK place of business, otherwise an address where documents can be delivered and receipt recorded. The website requirement I found applies to companies and LLPs, not sole traders. Emails replying to pilot requests "as DocsDue" may be business letters. | Add the operator's name and a service address to the email signature, once you decide the address. Ask whether Part 41 applies at all to a business run from India. | Yes |
| **R5** | **Lawful basis for the pilot form: consent vs legitimate interests** | Approved update 3 asked for a consent tick box, so the notice relies on **consent** (Art 6(1)(a)) with withdrawal explained, and stores the notice version with each request as a record. ICO guidance (quoted in commentary) says that where agreement is a condition of the service, consent is unlikely to be the most appropriate basis. For a B2B enquiry, legitimate interests is the common choice. | Ask the solicitor. Switching to legitimate interests is a wording change: the tick box becomes "I have read the privacy notice and understand my details are used only to reply", and the notice gets a short balancing statement. | **Yes** |
| **R6** | **Replies sent from a consumer Gmail account** | Google Workspace customers get Google's Data Processing Addendum; commentary says consumer Gmail usually comes without one. So there is no Art 28 contract for the emails holding pilot contacts. The notice says Google holds the emails "under its own terms". | Move `CONTACT_EMAIL` to a business mailbox with a DPA (for example Workspace on the future docsdue.uk domain). The swap is one line in `business.py`, plus `EMAIL_PROVIDER`. | Advisable |
| **R7** | **Processor contracts with Render and Supabase not reviewed** | Render publishes a DPA (render.com/dpa) and a sub-processor list (render.com/trust). Supabase publishes a DPA and a dated sub-processor list (June 2026 version seen in search). Both are US-headquartered, and sub-processors may be outside the UK. Neither text was opened here. Commentary suggests Supabase's DPA names a Singapore entity under Irish law; that is **unverified**. | Accept each provider's DPA in its dashboard. Record the contracting entity and sub-processors. Check whether provider support access means further transfers to mention. | Yes (review) |
| **R8** | **Complaints procedure (DPA 2018 s.164A, inserted by the Data (Use and Access) Act 2025)** | Per law-firm commentary, in force from **19 June 2026** (SI 2026/82). Controllers must make it easy to complain (for example electronically), acknowledge within **30 days**, and tell people about the right in privacy notices. Commentary says there is no small-business exemption. | The notice now says to complain to us first, with acknowledgement within 30 days, and that people may complain to the ICO. Keep a log of complaints. Ask whether email alone "facilitates" complaints well enough. | Confirm |
| **R9** | **ICO data protection fee** | Every organisation or sole trader processing personal data must pay unless exempt (ICO fee page, via search). One commentary lists an exemption for processing **only** for advertising, marketing and PR of your own business, which a pilot-enquiry form *may* fit. Whether a controller outside the UK must pay was **not answered** by what I read. | Run the ICO's self-assessment (ico.org.uk/fee) once establishment (R2) is settled. | Confirm |
| **R10** | **A security cookie from the host's network** | Render staff said (community forum, 2022) that Cloudflare sits in front of all Render services, and users report Cloudflare's `__cf_bm` cookie on onrender.com. The site's own code sets none. PECR reg 6, with the Schedule A1 exceptions added by the DUAA from 5 Feb 2026, treats strictly necessary security storage as exempt, so **no banner** is needed either way; it must just be listed. | After the first deploy, run the check in `COOKIES_AND_TRACKING.md`; if the cookie is present, add it to `/cookies`. | No |
| **R11** | **Retention depends on a manual purge** | The notice promises deletion within 12 months; the code does not delete on its own. | `docs/DEPLOY_DEMO.md` now says to run `purge --older-than-days 335` at least monthly, and to delete the matching emails. A scheduled job would remove the dependence on memory. | No |
| **R12** | **Accessibility (Equality Act 2010)** | Service providers must make reasonable adjustments, anticipating needs, online as well as offline (commentary; the EHRC services code was not read). The audit found four open demo issues (F1–F4). | `/accessibility` states them honestly and gives a contact route. Fix F1 (2.1.4, Level A) and F2 first. | No |
| **R13** | **Terms of use** | No governing law or jurisdiction is chosen (the operator is in India and the audience is in the UK). The liability wording keeps the carve-outs UK law requires (death or personal injury through negligence, and fraud), but its reasonableness for business users (UCTA 1977) and its fairness for any consumer (CRA 2015) were not assessed. | Have the terms drafted or reviewed. **Nothing has been invented:** no prices, no SLAs, no subscription terms. | **Yes** |
| **R14** | **Direct marketing (PECR reg 22)** | Replying to a request is not marketing. Later promotional emails to sole practitioners or partnerships (which count as "individual subscribers") would need consent or the soft opt-in. | The notice promises no marketing lists; keep it that way unless you add a separate opt-in. | If marketing starts |
| **R15** | **Selling later (Consumer Contracts Regulations 2013, CRA 2015)** | These apply between a trader and a consumer only, so a B2B sale to a firm is outside the 2013 Regulations. A sole practitioner acting for their business is not a consumer either. Nothing is sold now. | `/refunds` says nothing is sold and that terms will be published before any sale. Revisit before taking any payment. | Before selling |

## 3. What specifically needs a solicitor

1. Establishment, territorial scope, a UK representative, and the transfer analysis for India (R1, R2).
2. The lawful basis for the form (R5), and sign-off of the privacy notice as a whole.
3. The terms of use: governing law, jurisdiction and liability (R13).
4. Whether a full geographic address and Part 41 disclosures are needed now (R3, R4).
5. The processor DPAs (R7) and the ICO fee (R9).

Once these are settled, set `LEGAL_REVIEWED = True` in `src/public/business.py` and bump `LEGAL_VERSION`. The draft label then disappears from every page.

## 4. Open questions for the operator

1. Where is the business established for tax and legal purposes: UK sole trader, Indian proprietorship, or neither yet?
2. Do you want to publish a postal or geographic address, and which one? (The `POSTAL_ADDRESS` blank.)
3. Will you move the contact address to a business mailbox (docsdue.uk) before opening the form?
4. Confirm the Supabase project region (London) and the Render region (Frankfurt) in the dashboards.
5. Who will run the monthly purge and email deletion (R11)?
6. Should the message field stay at up to 2,000 characters, or be shorter for data minimisation? (It is optional.)

## 5. What was done in code (for context)

| PR | Change |
|---|---|
| #23 | Business details in one constant module; draft privacy, terms, cookies and refunds pages; the consent tick box stating why; footer links; env-var copies of operator details removed; 23 planted defects caught |
| #45 | WCAG 2.2 AA audit, `/accessibility` statement, findings reported to their owners |
| This PR | These notes |

No analytics, embeds, CDNs or third-party fonts exist, so no cookie banner is needed (`docs/compliance/COOKIES_AND_TRACKING.md`).

## Sources

**Read via web-search result summaries only** (the pages themselves were blocked here); verify each against the primary text:

- ICO, *Updated guidance on international transfers published* (news, Jan 2026) and *A guide to international transfers*: ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/international-transfers/. Commentary: Kennedys (2026), Freeths (2026), McDermott (2026).
- Search found no UK adequacy regulations for India. Digital Policy Alert's tracker on the UK–India FTA reports no binding data-transfer provisions.
- UK GDPR Art 27 (legislation.gov.uk/eur/2016/679/article/27); Fieldfisher's UK GDPR commentary; gdpr-text.com (UK) Art 27.
- Electronic Commerce (EC Directive) Regulations 2002, reg 6 (legislation.gov.uk/uksi/2002/2013/regulation/6); SCL commentary.
- Companies Act 2006, Part 41 explanatory notes (legislation.gov.uk/ukpga/2006/46/notes/division/10/39/12); ICAS, *Business names and other disclosures: a reminder*; Business Companion; Companies (Substitution of Section 1201) Regulations 2009, as described there.
- ICO *What is valid consent?* (cy.ico.org.uk), as quoted by SecurityWeek and RPC: "If you require someone to agree to processing as a condition of service… consent is unlikely to be the most appropriate lawful basis".
- Google Workspace Individual help (support.google.com/google-workspace-individual/answer/10757067), on the DPA for commercial use; Sprintlaw on Gmail and Drive.
- Render DPA (render.com/dpa) and trust page (render.com/trust); Supabase sub-processor list (supabase.com/legal/subprocessor-list/June-1-2026.pdf) and data-residency FAQ.
- Data (Use and Access) Act 2025:
  - complaints from 19 June 2026 (CMS, Mishcon de Reya, DLA Piper, Bratby Law, citing SI 2026/82 and new s.164A DPA 2018);
  - Schedule 12 / PECR Schedule A1 storage exceptions in force 5 Feb 2026 (legislation.gov.uk/ukpga/2025/18/schedule/12; Blake Morgan; Lewis Silkin; Inside Privacy on the ICO's 29 April 2026 guidance update).
- ICO data protection fee (ico.org.uk/fee, ico.org.uk/no-fee); Sprintlaw on fee exemptions.
- Equality Act 2010 ss.20 and 29, as described by Scope (business.scope.org.uk) and Taylor Wessing; the EHRC Services Code itself was not read.
- Consumer Contracts Regulations 2013 (legislation.gov.uk/uksi/2013/3134); Keoghs and Netlawman on scope.
- Render community forum: *Is Render using Cloudflare?*, and the `__cf_bm` cookie thread (community.render.com).

**Read in full:**

- W3C WCAG 2.2 success criteria text, from `wcag-guidelines-mcp` 2.0.0 on npm (W3C data, MIT-packaged), tarball sha256 `9c293fc360cb333cfb9f348d2b4d9835a1f162e7b81abd22b0e240511d4fb6dc`.
- This repository's code, config and docs, cited by path above.

**Not read at all:** the full text of UK GDPR Art 13, PECR reg 6, DPA 2018 s.164A, the CRA 2015, UCTA 1977, the EHRC Services Code, and Render's and Supabase's DPAs.
