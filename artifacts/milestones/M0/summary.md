# M0 verification summary

Result: **PASS** (generated 2026-10-12T14:39:22+00:00)

- Baseline commit `f1fdaea2ba` on `claude/magical-curie-j3415s` (dirty: False), Python 3.12.3, pytest 9.1.1
- Offline pytest: 333 passed, 0 failed, 0 errors, 6 expected-failures (known gaps), 0 skipped
- Network isolated: True; secret-like environment variables scrubbed: 23
- Evalset: 53 attempted; label denominators {'counterparty': 49, 'date': 49, 'doc_type': 53, 'total': 49}; 8 image files sent as bytes; 0 PDFs
- REPORT.md sections with no raw JSON behind them: ['evalset/chain(gemini,gemini_backup,groq)']
- Rule doc_types the extractor cannot emit: {"ltd_year_end.yaml": ["asset_invoice", "directors_loan_record"], "sole_trader_sa.yaml": ["debtors_creditors_list", "vat_return"], "vat_quarterly.yaml": ["takings_record"]}

## Problems
- none

## Notes
- none
