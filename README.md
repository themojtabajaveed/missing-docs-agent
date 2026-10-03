# Missing-Docs Agent

An AI agent that works out which documents a UK accountancy client has NOT sent, and chases them politely, with a human approving every email.

> Status: Day 1 (rules + synthetic data + scaffold). All data in this repo is **synthetic**. This tool gives no tax advice and files nothing.

## What it does (target)
1. Intake client uploads (PDF, photo, CSV)
2. Classify + extract (date, amount, supplier, type, tax year) with per-field confidence
3. Checklist engine compares what arrived to what that client type needs
4. Light reconciliation (invoice vs bank line, duplicates)
5. Drafts a specific chase email; accountant approves in one click; reminders at 3/7/14 days
6. Dashboard + audit log
7. Eval: labelled test docs, accuracy report

## Repo map
- `rules/` checklist rules per client type, each rule cites a gov.uk source
- `data/synthetic_clients/` 9 fictional clients with documents + `expected.json` ground truth
- `scripts/generate_synthetic.py` regenerates the pack (seeded)
- `src/checklist/engine.py` deterministic rules engine (works today)
- `src/{intake,extract,reconcile,chase,dashboard}` Day 2+
- `n8n/` workflow exports, `evals/` test sets and reports, `docs/` architecture

## Try it
    pip install pyyaml
    python scripts/generate_synthetic.py
    python src/checklist/engine.py
