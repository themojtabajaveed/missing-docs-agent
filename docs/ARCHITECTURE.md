# Architecture (text diagram)

    Client upload (email / form / folder)
            |
      [n8n: intake workflow]  --stores file-->  Supabase Storage
            |
      [Extractor: Claude/GPT API, structured JSON + confidence]
            |  low confidence -> status "unclear" -> human review queue
            v
      Supabase Postgres: clients, documents, extractions, checklist_results, chases, audit_log
            |
      [Checklist engine: rules/*.yaml, deterministic Python]   <- no LLM, auditable
            |
      [Reconciler: invoices vs bank lines, duplicates]
            |
      [Chase drafter: LLM writes email from the missing-items list ONLY]
            |
      Human approval gate (dashboard button)  --approved-->  Gmail sandbox send
            |
      [Scheduler: 3 / 7 / 14 day reminders, stops when item arrives]
            |
      Streamlit dashboard + audit log of every decision

## Design rules
- LLM extracts and drafts; rules decide what is missing. Keeps behaviour explainable.
- Nothing is sent without human approval.
- Synthetic data only. No tax advice. No filing.
- Every checklist rule cites its public source.

## Known Day 1 limits
- Engine reads ground-truth classifications; Day 2 feeds it LLM extractions.
- Rule "loans" accepts either agreement or lender statement; ltd02's expected.json lists loan_statement as missing, the engine does not. Decide: require both?
- SA retention-period note in sole_trader_sa.yaml is unverified; verify before client use.
