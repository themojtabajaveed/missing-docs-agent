# VOID: not a measurement. Baseline-on-new-fixtures attempt, 10 Dec 2026

**Do not cite any number from this run.** It was the one authorised attempt to run the old prompt from `main` (prompt v3, system sha256
`521f4938f157…`, the same prompt as the October baseline) on the rewritten dev_v1 fixtures (manifest content `7ab7831761d04d98`, the approved labels).
The provider refused it: of the 116 extractable documents, **109 got HTTP 429 (rate limited)** and only the first 7 calls were answered. The harness
retries once only when the provider asks for a wait of 60 s or less; it did not retry any of the 109, so each asked for longer. It started 13 minutes
after the v4.3 run's 126 calls ended, which is consistent with a provider quota running out, but the Gemini tier is undetermined from this session, so
that cause is not verified.

The report in this directory was computed over 7 answered documents and 109 provider failures. Its figures are the provider failing, not prompt v3
reading the documents: there is no baseline number on the new fixtures, and none may be quoted from this run. That row was **still unmeasured** when this note was written; it was measured once afterwards, as its own row and approved as a measurement: 68/116, run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T082813Z`, files on branch `claude/compassionate-bohr-l8ziz5` at commit `13c7ca2`. It goes to a follow-up session, as instructed;
it was not re-run here, approximated or estimated.

How it was run, for the follow-up session to repeat once:

- code: a worktree of `main` at `8b80b9e` with exactly these files overlaid from branch commit `53a0ee5` (hence `dirty: true` in run.json): the 42
  rewritten files in `data/eval/dev_v1/`, `data/eval/manifests/dev_v1.json`, `data/eval/manifests/FROZEN.json`. Main's own manifest check and live-run
  guard accepted them unchanged.
- command (in that worktree): `make eval-live CONFIRM_SYNTHETIC=1 PROVIDER=gemini:gemini-3.5-flash-lite DATASET=data/eval/manifests/dev_v1.json SCHEMA=v3`
- scoring: report.json is main's scorer. For the new definition, rescore the raw replies with the branch's `src/evalkit/metrics.py` against
  `data/eval/manifests/dev_v1.json`; doc_type, date, total and counterparty are scored by the same code on main and on the branch, so the
  all-four-fields count is the same either way; only the issue rule and the extra issuer field differ.
- run it when the provider quota is fresh, not right after another full run.

`evalkit rescore` on the v4.x branch reports this run DIFFERENT in `issuer_extra` only: main's scorer, which wrote report.json, has no extra
issuer field. That is expected and does not matter: the run is void.
