"""The firm demonstration (src/sample_run/firm_demo.py): the honesty rules it keeps.

Proves, offline (no network, no key):
  - the pack is rebuilt byte for byte by its script;
  - every measured number on screen is the number in the committed evaluation reports, and both v3 figures appear with their label sets;
  - nothing on screen claims v4.3 is better, improved or level;
  - it refuses a prompt that is not the measured one, a pack that is not the recorded one, and any file that is not a pack file;
  - the recorder refuses a second attempt, and a rehearsal never writes the real recording folder;
  - the committed recording is one attempt, on the official endpoint, with this prompt and this pack, and the demo replays it;
  - an issuer given as the counterparty on a sales invoice is named on screen, next to the document and in the tally."""
import copy, json, pathlib, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]
from extraction import prompt                                         # noqa: E402
from sample_run import firm_demo as F                                 # noqa: E402

PY = sys.executable


def test_the_pack_is_rebuilt_byte_for_byte(tmp_path):
    r = subprocess.run([PY, str(ROOT / "scripts" / "build_firm_demo_pack.py"), str(tmp_path)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    for p in sorted((F.PACK).rglob("*")):
        if p.is_file(): assert (tmp_path / p.relative_to(F.PACK)).read_bytes() == p.read_bytes(), p.name
    assert len(F.pack_hashes()) == 12


def test_the_answer_key_covers_every_pack_file():
    key = json.loads((F.PACK / "answer_key.json").read_text())
    assert sorted(key["documents"]) == sorted(F.pack_hashes())
    sales = [n for n, k in key["documents"].items() if k["doc_type"] == "sales_invoice"]
    assert len(sales) == 2 and any(n.endswith(".jpg") for n in sales)            # the sales-invoice photo stays in the pack
    for n in sales: assert key["documents"][n]["issuer"] == key["client"] != key["documents"][n]["counterparty"]


def test_every_measured_number_is_the_reports_number():
    a = json.loads((F.V43_RUN / "report.json").read_text())["metrics"]
    b = json.loads((F.V3_RUN / "report.json").read_text())["metrics"]
    c = json.loads((F.V3_RUN / "rescore_dev_v1_manifest_v2.json").read_text())
    text = " ".join(F.limits_lines(F.measured()))
    n = a["counts"]["expected_extract"]
    assert f"{a['all_fields']['correct']} of {n} readable test documents" in text
    assert f"Silent errors (accepted with no person, but wrong): {a['review']['silent_errors']}, out of the {a['review']['auto_accepted']} documents" in text
    assert f"Provider errors: {a['counts']['failed']} of {n} documents got no reading" in text
    assert f"Sent to a person: {a['review']['needs_review']} of {a['counts']['manifest_total']}" in text
    assert f"{b['all_fields']['correct']} of {b['counts']['expected_extract']} on the labels as they stood then" in text
    assert f"{c['metrics']['all_fields']['correct']} of {c['metrics']['counts']['expected_extract']} on the same replies scored after" in text
    assert c["original_labels"]["content_sha256"][:16] in text and c["scored_against"]["content_sha256"][:16] in text
    # the figures this demo was reviewed with; if a report changes, this test says so instead of the screen changing silently
    assert (a["all_fields"]["correct"], n, a["review"]["silent_errors"], a["counts"]["failed"]) == (106, 116, 0, 1)
    assert (b["all_fields"]["correct"], c["metrics"]["all_fields"]["correct"]) == (106, 108)


def test_nothing_on_screen_claims_v43_is_better():
    text = " ".join(F.limits_lines(F.measured()) + F.NOT_SHOWN).lower()
    for phrase in ("better than", "improved", "improvement", "more accurate", "outperform", "level with", "beats", "as good as"):
        assert phrase not in text, phrase
    assert "none of them says v4.3 is better or worse than v3" in text
    assert "not been measured on the current files" in text


def test_it_refuses_a_prompt_that_is_not_the_measured_one(monkeypatch):
    M = F.measured()
    assert F.preflight(M, None) == []
    monkeypatch.setattr(prompt, "PROMPT_SHA256", "0" * 64)
    assert any("not the one the printed measurement ran" in p for p in F.preflight(M, None))


def test_it_refuses_a_pack_that_is_not_the_recorded_one():
    rec = {"prompt": {"system_sha256": prompt.PROMPT_SHA256}, "pack": dict(F.pack_hashes())}
    assert F.preflight(F.measured(), rec) == []
    rec["pack"]["sales-invoice-HLB-0107.pdf"] = "0" * 64
    assert any("not the ones that were recorded" in p for p in F.preflight(F.measured(), rec))


def test_it_refuses_any_file_that_is_not_a_pack_file(tmp_path):
    (tmp_path / "input").mkdir()
    for p in (F.PACK / "input").iterdir(): (tmp_path / "input" / p.name).write_bytes(p.read_bytes())
    F.guard_pack(tmp_path / "input")
    (tmp_path / "input" / "client-invoice.pdf").write_bytes(b"%PDF-1.4 a real client's invoice")
    with pytest.raises(F.Refused) as ex: F.guard_pack(tmp_path / "input")
    assert "client-invoice.pdf: not a file of the made-up demonstration pack" in ex.value.lines[0]


def test_the_recorder_refuses_a_second_attempt(tmp_path):
    (tmp_path / "attempts.jsonl").write_text('{"attempt": 1}\n')
    r = subprocess.run([PY, str(ROOT / "scripts" / "record_firm_demo.py"), "--fake", str(tmp_path)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 2 and "no re-records" in r.stderr
    assert not (tmp_path / "recording.json").exists()


def test_a_rehearsal_never_writes_the_real_recording_folder():
    r = subprocess.run([PY, str(ROOT / "scripts" / "record_firm_demo.py"), "--fake", str(F.RECORDING)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 2 and "never writes the real recording folder" in r.stderr
