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

`tests/test_demo_modes.py`: 16 passed (3 failed before this change). The full suite was still running when this was committed; its result follows in the next commit.

## For the owner

To follow with the full-suite result.
