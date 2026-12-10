# Night build, 10 December 2026: the local demo's config approval

## The defect

`scripts/demo.py` (lines 173 to 175 before this change) approved the demo's model config against the October v3 eval report,
`evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z/report.json`. The product's approval gate
(`src/extraction/ops.py`, `check_report`) is right to refuse that report once the code's prompt is v4.x and its schema is 4, so
`build()` stopped with `OpsError: the eval report does not support this config: the run used a different prompt than this code's;
the run used schema version 3, not 4`, and the three `--check` tests in `tests/test_demo_modes.py` failed on it. It is the same stale
report path that `scripts/build_sample_demo.py` had, fixed there on `docsdue/firm-demo-v4-3` in bb9f4cd.

## Provenance, corrected

An earlier report said these three tests "also fail before this work". That was wrong. They pass on `main` at 8b80b9e (16 passed in
`tests/test_demo_modes.py`) and first fail at d1df9b5, the v4.1 commit: the defect came in with the v4 prompt chain. The same correction
is now in the body of PR #72.

## The change

One edit, in `scripts/demo.py` only. `build()` imports `DEMO_REPLAY_RUN` and `DEMO_REPLAY_APPROVAL` from `scripts/build_sample_demo.py`
and approves the config on that run's report with that statement, exactly as the sample-demo build does. No second statement was
written. Nothing under `src/` changed, no schema changed, and no test was changed, skipped or deleted.

The run it approves on is the v4.3 dev run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T033204Z`, prompt sha256 1c00bad3f2ac,
schema 4: 106/116 on manifest dev_v1@7ab78317, label set 7ab7831761d04d98. The approval stays a demo replay approval: the demo calls
no model (it uses the fake provider), and v4.3 has not passed the product's own approval gate.

## Tests

- `tests/test_demo_modes.py` on the base commit b89c7a2, before the change: 3 failed, 13 passed, each on the `OpsError` above.
- The same file after the change: 16 passed.
- Full suite after the change: 1598 passed, 2 failed, 6 xfailed, 112 errors. All of the failures and errors are environmental, not this change:
  - ClamAV: 1 failure and 6 errors (`clamd` is not installed in this container).
  - Browser tests: 1 failure (`test_upload_page_browser`, the axe run) and 106 errors (Playwright's pinned headless Chromium build is not
    in this container).
- `tests/test_measurement_claims.py` passes with this note in place: 12 passed.

## For the owner

1. **The statement names the other script.** `DEMO_REPLAY_APPROVAL` says the approval is "given only in the throwaway demo database
   scripts/build_sample_demo.py builds and deletes". It was reused as it stands, as instructed, so in `scripts/demo.py`'s database that
   clause names the wrong script. Its other claims hold there: it is not a product approval, v4.3 is a draft, and the database is thrown
   away (`demo.py` deletes its work directory when it stops). While the demo runs, `approved_by` can be read through
   `GET /v1/tenants/{tid}/extraction-policy`; no static screen shows it. A wording that is true for both, at 184 characters (the
   column allows 200), for the owner to accept or replace:
   "DEMO REPLAY APPROVAL, NOT A PRODUCT APPROVAL: for the v4.3 draft config (run 20261210T033204Z), given only in the throwaway database
   build_sample_demo.py or demo.py builds and deletes."
   Not applied. Changing it means updating the `DEMO_REPLAY_STATEMENT` literal in `tests/test_firm_demo.py` and regenerating the
   snapshot with `make sample-demo`.
2. **`scripts/m5_audit.py` has the same stale October report path** (its approve-config step). It was not touched tonight.
3. **The body of PR #73** says the three `test_demo_modes` failures are "v4.3's own known failures". They came in at d1df9b5 (v4.1). That
   body is the owner's, so it was not edited.
4. **This branch is based on `docsdue/firm-demo-v4-3`**, because it needs that branch's constants in `scripts/build_sample_demo.py`, so it
   stacks on PR #73. No pull request has been opened for it.
