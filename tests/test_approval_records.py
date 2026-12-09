"""The committed approval records (evals/m4/approvals/) agree with the eval reports they rest on, and the current one with this code's prompt.

Proves:
  (a) every record names a committed report whose SHA-256, run id, prompt version and schema version are the record's, and, where the record
      carries a prompt hash, that hash is the report's own (so a record cannot claim a hash its evidence does not have);
  (b) exactly one record is for the running prompt (PROMPT_SHA256), and extraction.ops.check_report accepts its report as it stands: the demo
      fixture re-applied by scripts/demo.py, scripts/build_sample_demo.py and scripts/m5_audit.py is that report. Changing the prompt again turns
      (b) red until a new approval run is recorded; the stale-hash refusal itself is tested in tests/test_approval_gate_stale_prompt.py.
Offline: reads files only, no database, no provider."""
import hashlib, json, pathlib
import pytest
from extraction import ops, prompt

ROOT = pathlib.Path(__file__).resolve().parents[1]
RECORDS = sorted((ROOT / "evals/m4/approvals").glob("*.json"))
DEMO_USERS = ["scripts/demo.py", "scripts/build_sample_demo.py", "scripts/m5_audit.py"]


def load(p): return json.loads(p.read_text())


@pytest.mark.parametrize("rec", RECORDS, ids=lambda p: p.name)
def test_each_record_matches_the_report_it_rests_on(rec):
    r = load(rec)
    rep = ROOT / r["eval_report"]
    meta = json.loads(rep.read_text())["meta"]
    assert hashlib.sha256(rep.read_bytes()).hexdigest() == r["eval_report_sha256"]
    assert (meta["run_id"], meta["prompt"]["version"], meta["schema_version"]) == (r["eval_run_id"], r["prompt_version"], r["schema_version"])
    assert (meta["provider_name"], meta["model_ids"]) == (r["provider"], r["model_id"])
    if "prompt_sha256" in r: assert r["prompt_sha256"] == meta["prompt"]["system_sha256"]


def test_exactly_one_record_is_for_this_prompt_and_the_gate_accepts_its_report():
    current = [load(p) for p in RECORDS if load(p).get("prompt_sha256") == prompt.PROMPT_SHA256]
    assert len(current) == 1, f"no single approval record for prompt {prompt.PROMPT_VERSION} ({prompt.PROMPT_SHA256})"
    r = current[0]
    assert r["prompt_version"] == prompt.PROMPT_VERSION and r["schema_version"] == prompt.SCHEMA_VERSION
    meta, sha = ops.check_report(ROOT / r["eval_report"], r["provider"], r["model_id"])
    assert sha == r["eval_report_sha256"] and meta["endpoint"] == "official"


def test_the_demos_re_apply_the_current_approval():
    r = next(load(p) for p in RECORDS if load(p).get("prompt_sha256") == prompt.PROMPT_SHA256)
    for f in DEMO_USERS:
        text = (ROOT / f).read_text()
        assert r["eval_report"] in text, f"{f} does not re-apply the approval for the running prompt"
