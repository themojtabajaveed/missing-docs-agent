# Baseline on the new fixtures: prompt v3, measured once (10 Dec 2026)

**Read this before citing the row.** Prompt v3 scores **68/116** on all four fields. v4.3 scores **106/116** on the **same 126 files and
the same approved labels** (dev_v1 content `7ab7831761d04d98`; v4.3 run `dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T033204Z`).
The gap is almost entirely the 42 rewritten sales invoices. On them v3 names the business that issued the invoice as the counterparty.
On 40 of them that issuer is the client itself. **This is the test moving, not v3 getting worse:** the prompt is byte-for-byte the October
one, on the same model. The documents it is read against changed. Do not set 68/116 beside the 108/116 (or 106/116) October figures:
those are prompt v3 on the *old* files.

## What moved, exactly

- **The files moved; the counterparty and issue labels did not.** The rewrite changed 42 sales-invoice files, from
  `Customer: <customer> / Billed to: <client>` to `Supplier: <client> / Billed to: <customer>`. Across all 126 documents, only two label
  fields differ from main's manifest: `addressed_to` (on those 42) and the new `issuer` field (110). `counterparty` and `issue` are
  unchanged on every document. Under the new labels the counterparty is the customer, as it was before. What changed is that the file now
  prints the client under "Supplier".
- **v3 has no way to follow the new convention.** Its prompt has no `issuer` field and no sales-invoice rule. It is not told who the
  client is. It defines counterparty as "the other business named (supplier, customer, bank)". The rewritten files print the client
  under "Supplier", and v3 reports that name.
- **The issue errors come from main's deterministic rule, not the model.** `src/validate.py` returns `wrong_client` whenever
  `addressed_to` is not the client. On a sales invoice correctly read as billed to the customer, that rule fires.

## The row (its own label set, its own files; not mixed with any other figure)

Label set: dev_v1 manifest content `7ab7831761d04d98` (approved labels). Files: the 126 dev_v1 files, 42 of them as rewritten at
`53a0ee5`. Prompt v3, system sha256 `521f4938f157…` (the October baseline's). Model `gemini-3.5-flash-lite`, official endpoint. Code: main
`8b80b9e`, unchanged under `src/`.

| | |
|---|---|
| processed / failed / unsupported | **116 / 0 / 10** of 126; reconciled; 10/10 unsupported refused for the right reason |
| doc_type | 116/116 |
| date | 116/116 |
| total | 116/116 |
| counterparty | **68/116**: 48 wrong values, 0 made up, 0 missed |
| **all four fields** | **68/116 = 58.6%** (95% CI 49.5–67.2%) |
| issue check (not one of the four) | 76/116: 38 `none` and 2 `wrong_year` reported as `wrong_client`, all 40 on rewritten files |
| silent errors | **0** (7 auto-accepted) |
| provider errors | 0 failed documents. **6 transient HTTP 503s** (dev-025, -040, -042, -061, -091, -114), each answered on the harness's single built-in retry |
| review rate | 119/126 = 94.4% |

**Where the 48 counterparty misses are:**
- 42 are on the rewritten sales invoices, all with the issuer given as counterparty:
  - 40 name the client, "Marlowe Dev Trading (SYNTHETIC)".
  - 2 (dev-105, dev-108, the `wrong_client` cases) name their third-party issuer.
- 5 are OCR misspellings (dev-032, -033, -036, -038, -039).
- 1 is a junk document read without its "(SYN)" suffix (dev-111).

For comparison only, on the same labels and files, v4.3 had 115 processed, 1 failed (dev-111, HTTP 503) and 10 unsupported, with 106/116 on all four fields.

## The six 503s: ruling

The six 503s were disclosed to the owner, who ruled on 10 Dec 2026 that this is a measurement, not void. No document failed, and every
503 was answered by the harness's own single retry (`src/evalkit/v3.py:77`), which no one invoked or changed. The accepted v4.3 run had
5 such 503 events, one of which ended as a failed document. Holding this run to a stricter standard than the run it is compared with
would be the dishonest choice.

## How it was run

As recorded in `../dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T034929Z/VOID_NOT_A_MEASUREMENT.md` (on the v4.3 branch):
- A worktree of main at `8b80b9e`.
- Overlaid from `53a0ee5`: the 42 rewritten files in `data/eval/dev_v1/`, `data/eval/manifests/dev_v1.json` and
  `data/eval/manifests/FROZEN.json`. This is why `dirty: true` appears in run.json.
- The command: `make eval-live CONFIRM_SYNTHETIC=1 PROVIDER=gemini:gemini-3.5-flash-lite DATASET=data/eval/manifests/dev_v1.json SCHEMA=v3`.
- One attempt, 4 h 39 min after the void one (03:49 → 08:28 UTC). No retry, re-run or re-record.

Two environment details, neither of which affects the result:
- **The interpreter came from outside the repo.** The `.venv` committed on main is a symlink to itself. A venv built from
  `requirements-dev.lock` (`--require-hashes`, `pip check` clean) was passed as `VENV=`.
- **`evalkit check` reports one problem, on a set this run doesn't use.** It flags `regression_v1`, because the overlaid FROZEN.json pins
  the branch's regression hash. The live-run guard for dev_v1 accepted it. The void attempt had the same state.

**Rescore.** report.json is main's scorer. The branch's scorer (`53a0ee5`) reports DIFFERENT in `issuer_extra` only. Every other metric is
identical, the issue confusion included. `issuer_extra` is 0/110, all "missed", because v3 has no issuer field. That is a structural zero,
not a measured miss.

## The manifest this run was scored on, and how to rescore it from this branch alone

On this branch, `data/eval/manifests/dev_v1.json` is main's older manifest, not the one this run was scored on. The scored manifest is
committed here, byte for byte:

| | |
|---|---|
| copy on this branch | `docs/manifest-history/dev_v1@7ab7831761d04d98.json` |
| introduced in | commit `0daa6d554fca2fb743ed467f6254e30ec4b6755a` ("Record the owner's approval of the 61 rewritten sales-invoice labels"), path `data/eval/manifests/dev_v1.json`, on `claude/a-v4-3-issuer-counterparty` |
| same bytes at | `53a0ee5` (the overlay source above), `a25f2aa` (the v4.3 run), and that branch's `data/eval/manifests/history/dev_v1@7ab7831761d04d98.json` |
| git blob | `69d1955a6d65232d92f8036a2cedd0945712ca1f` |
| file sha256 | `624431e1222b995d2d224d4eb87e10de5568f0baa14518de247cc5568b0359bf` (113,711 bytes) |
| manifest content_sha256 | `7ab7831761d04d98089613770c5670f03891849e62490d86023a2d2079620b39`, matching run.json |

**Why `docs/` and not this run folder.** This file records the label approval with the operator's name, written out, in `decided_by`.
`tests/test_public_legal.py::test_the_contact_address_location_and_operator_are_each_written_once` allows that name only in
`src/public/business.py`. It scans every tracked file except `docs/`, `artifacts/` and `*.md`. A copy in this folder makes that test fail;
it was tried and it did. `docs/manifest-history/` is where the v4.3 branch already keeps such an archive, byte for byte (commit `3b71b5f`).

**How to rescore.** `evalkit rescore` does not find this copy. It looks only in `data/eval/manifests/` and its `history/`. Run this from
the repo root instead:

```
PYTHONPATH=src .venv/bin/python -c 'import json,pathlib as p;from evalkit import manifest as M,metrics as X;r=p.Path("evals/m4/runs/dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T082813Z");m=M.load(p.Path("docs/manifest-history/dev_v1@7ab7831761d04d98.json"));t=json.loads((r/"run.json").read_text());s=json.loads((r/"report.json").read_text())["metrics"];assert m["content_sha256"]==t["dataset"]["content_sha256"]==M.content_sha256(m["docs"]);f=X.score(m,[json.loads(l) for l in (r/"raw.jsonl").read_text().splitlines() if l.strip()],t["threshold"]["auto_accept_min_confidence"],t.get("prices"));n=lambda x:json.loads(json.dumps(x,sort_keys=True));print("IDENTICAL" if n(f)==n(s) else "DIFFERENT")'
```

On this branch it prints `IDENTICAL`, recomputing every metric in report.json from the 126 raw rows. Scoring reads only the raw replies and
the labels, not the fixture files, so the 42 rewritten files at `53a0ee5` are not needed to rescore. They are needed to re-run.

## What this does not prove

- It does not show v4.3 is better than v3 in general. Most of the gap is the one convention the rewritten files encode, and v3 was never
  given it.
- It does not show v3 regressed. The prompt and model are the same, and the documents are different.
- It does show that on a realistic sales-invoice layout, v3 alone reports the issuer as counterparty. The old files, which printed the
  customer under "Customer", never tested that.
- It is one run on 116 synthetic documents, with generator labels that have not been independently reviewed. The 95% interval is about
  ±9 points. It covers one model, on one day, on a Gemini tier that cannot be determined from this session, and says nothing about
  held-out or real client files.
- **Cost: none computed.** 96,783 input and 37,122 output tokens, with no prices supplied.
