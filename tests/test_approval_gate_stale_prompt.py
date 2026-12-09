"""The eval gate refuses a stale prompt hash: an approval made for another prompt cannot be re-applied, and cannot be used.

The stale evidence here is not invented: it is the committed v3 approval (evals/m4/approvals/gemini-3.5-flash-lite__20261012.json) and the eval
report it rests on. The code under test runs prompt v4, so that report's prompt hash no longer matches.

Proves:
  (a) approve-config refuses that report, and for that reason ONLY (every other check of extraction.ops.check_report passes on it), so the
      prompt-hash comparison is what does the refusing; no config row is written;
  (b) the worker refuses a config carrying that report's prompt hash, and makes no provider call; the same config carrying the current hash
      is used, so the hash is the only difference between the two outcomes.

Negative check (by hand, not committed): with the hash comparison removed from extraction.ops.check_report, (a) fails; with it removed from
the worker's config selection, (b) fails. Part of: make test-extraction (run by pytest tests)."""
import json, pathlib
import pytest
import intake_fixtures as X
from extraction import ops, prompt
from test_extraction_worker import OP, INVOICE, approve, policy, send, res, fake, api  # noqa: F401  (fixtures)
from test_isolation import db

ROOT = pathlib.Path(__file__).resolve().parents[1]
V3_APPROVAL = json.loads((ROOT / "evals/m4/approvals/gemini-3.5-flash-lite__20261012.json").read_text())
V3_REPORT = ROOT / V3_APPROVAL["eval_report"]
V3_SHA = json.loads(V3_REPORT.read_text())["meta"]["prompt"]["system_sha256"]


def test_the_committed_v3_approval_is_stale_under_this_prompt():
    assert V3_APPROVAL["prompt_version"] == "v3" and len(V3_SHA) == 64
    assert V3_SHA != prompt.PROMPT_SHA256, "this file is only meaningful while the running prompt differs from the v3 approval's"


def test_approve_config_refuses_the_v3_report_and_only_for_its_prompt_hash(env):
    c = env.conn("mda_service")
    try:
        with pytest.raises(ops.OpsError) as e:
            ops.approve_config(c, provider=V3_APPROVAL["provider"], model=V3_APPROVAL["model_id"], key_env=V3_APPROVAL["key_env"], supports_pdf=True,
                               supports_images=True, report_path=V3_REPORT, approved_by="re-applying the v3 approval under a different prompt")
    finally: c.close()
    assert str(e.value) == "the eval report does not support this config: the run used a different prompt than this code's"
    assert db(env, "SELECT count(*) FROM mda.model_configs", **OP) == ("rows", [(0,)])


@pytest.mark.parametrize("which", ["v3_approval_hash", "current_hash"])
def test_the_worker_uses_a_config_only_if_its_prompt_hash_is_this_codes(env, api, fake, which):
    sha = V3_SHA if which == "v3_approval_hash" else prompt.PROMPT_SHA256
    cid = approve(env, sha=sha); policy(env, [cid])
    uid = send(env, api, X.text_pdf(INVOICE))
    if which == "v3_approval_hash":
        assert env.drain_extraction(fake.url) == ["failed:no_approved_config_for_this_prompt"] and fake.requests == []
        assert res(env, uid)[:2] == ("failed_recoverable", "no_approved_config_for_this_prompt")
    else:
        assert env.drain_extraction(fake.url) == ["extracted"] and len(fake.requests) == 1
        state, _, _, _, cfg, used_sha, *_ = res(env, uid)
        assert (state, str(cfg), used_sha) == ("extracted", str(cid), prompt.PROMPT_SHA256)
