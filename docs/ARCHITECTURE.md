# Architecture

Target design. Status of each component is marked **[built]** or **[planned]**.

    Client upload (email / web form / shared folder)                      [planned]
            |
      n8n intake workflow  --> file storage (Supabase Storage)            [planned]
            |
      Extractor: Claude/GPT API -> structured JSON + per-field confidence [planned]
            |   low confidence -> status "unclear" -> human review queue
            v
      Postgres (Supabase): clients, documents, extractions,
                           checklist_results, chases, audit_log           [planned]
            |
      Checklist engine: rules/*.yaml + src/checklist/engine.py            [built]
            |
      Reconciler: invoices vs bank lines, duplicates                      [planned]
            |
      Chase drafter: LLM writes email from the missing-items list only    [planned]
            |
      Human approval gate (dashboard button)                              [planned]
            |  approved
      Gmail sandbox send  -> reminders at day 3 / 7 / 14, stop on arrival [planned]
            |
      Streamlit dashboard + audit log of every decision                   [planned]

## Components

**Rules (`rules/`)** [built]. YAML per client type. Declarative so an accountant can read and change them without touching code. Each rule links to its public source.

**Checklist engine (`src/checklist/engine.py`)** [built]. Inputs: profile (type, flags, period) and classified documents. Output per rule: `complete | missing | unclear` plus detail. Handles monthly coverage, conditional rules, validity checks (VAT number), duplicate flags.

**Extractor** [planned]. Prompt + JSON schema returning doc type, date, amount, supplier, tax year/period and a confidence per field. Below threshold means `unclear`, which goes to a human, not a guess.

**Reconciler** [planned]. Match invoice totals/dates to bank lines; flag unmatched items and duplicates. Informational only.

**Chase drafter** [planned]. Receives only the structured missing-items list and client first name. Cannot invent requirements. Output is a draft; a person approves.

**Scheduler** [planned]. Reminders at 3, 7, 14 days; cancels when the item arrives.

**Audit log** [planned]. Every extraction, rule result, draft, approval and send with timestamp and actor.

## Design decisions
1. **Rules decide, AI reads.** Compliance-adjacent output must be explainable. LLMs are used where fuzzy input needs reading (documents) and writing (emails), never to decide what is required.
2. **Human approval before any send.** Protects the accountant's client relationships.
3. **Declarative YAML rules.** Add a client type by adding a file.
4. **Synthetic data with ground truth.** Lets us measure accuracy honestly and share the repo publicly.
5. **Unclear is a first-class result.** Better to ask a human than to guess.

## Out of scope
Tax advice, calculations, HMRC filing, real client data, payments.

## Evaluation plan
40-60 labelled documents (clean, photographed, rotated, handwritten-style, duplicates). Report per-field extraction accuracy, document-type accuracy, missing-item precision/recall, and the share routed to human review. Results published in `evals/`.
