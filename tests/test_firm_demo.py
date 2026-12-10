"""The firm demonstration (src/sample_run/firm_demo.py): the honesty rules it keeps.

Proves, offline (no network, no key):
  - the pack is rebuilt byte for byte by its script;
  - every measured number on screen is the number in the committed evaluation reports, and both October v3 figures appear with their label sets;
  - the like-for-like v3 baseline is read from its committed record, shown beside v4.3 with its 503s and its provenance, and refused if it
    does not name the v4.3 run's files and labels;
  - nothing on screen claims v4.3 is better, improved or level;
  - it refuses a prompt that is not the measured one, a pack that is not the recorded one, and any file that is not a pack file;
  - the recorder refuses a second attempt, and a rehearsal never writes the real recording folder;
  - the committed recording is one attempt, on the official endpoint, with this prompt and this pack, and the demo replays it;
  - an issuer given as the counterparty on a sales invoice is named on screen, next to the document and in the tally."""
import copy, json, pathlib, re, subprocess, sys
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
    labels = json.loads((F.V43_RUN / "run.json").read_text())["dataset"]["content_sha256"][:16]
    assert f"Provider errors: {a['counts']['failed']} of {n} documents in the v4.3 run (label set {labels}) got no reading" in text
    assert f"{a['all_fields']['correct']} of {n} readable test documents ({F.pct(a['all_fields']['correct'], n)}, 95% range" in text
    assert f"on label set {labels}. Prompt v4.3, one run" in text
    assert f"Sent to a person: {a['review']['needs_review']} of {a['counts']['manifest_total']}" in text
    assert f"{b['all_fields']['correct']} of {b['counts']['expected_extract']} on the labels as they stood then" in text
    assert f"{c['metrics']['all_fields']['correct']} of {c['metrics']['counts']['expected_extract']} on the same replies scored after" in text
    assert c["original_labels"]["content_sha256"][:16] in text and c["scored_against"]["content_sha256"][:16] in text
    # the figures this demo was reviewed with; if a report changes, this test says so instead of the screen changing silently
    assert (a["all_fields"]["correct"], n, a["review"]["silent_errors"], a["counts"]["failed"]) == (106, 116, 0, 1)
    assert (b["all_fields"]["correct"], c["metrics"]["all_fields"]["correct"]) == (106, 108)


def test_the_like_for_like_baseline_is_the_records_number():
    r = json.loads(F.V3_BASELINE.read_text())
    lines = F.limits_lines(F.measured())
    text = " ".join(lines)
    k, n = r["all_four_fields"]["correct"], r["all_four_fields"]["of"]
    assert f"these same {r['dataset']['samples']} files and this same label set ({r['dataset']['content_sha256'][:16]}, in which the owner approved " \
           "the 42 rewritten sales invoices and their new labels)" in text
    assert f"v3, {k} of {n} ({F.pct(k, n)}); prompt v4.3, 106 of 116" in text
    assert f"{r['counterparty_misses']['rewritten_sales_invoices']} of v3's {r['counterparty_misses']['total']} other-party misses" in text
    assert "The target moved; v3 did not regress." in text
    assert f"{r['provider']['transient_http_503']} transient provider errors (HTTP 503), each answered by the one built-in retry, " \
           f"{r['provider']['failed_documents']} failed documents" in text
    on = [x for x in json.loads((ROOT / "evals/m4/measurements.json").read_text())["rows"] if x["run_id"].endswith("20261210T082813Z")][0]["files_on"]
    assert on == {"branch": "claude/compassionate-bohr-l8ziz5", "commit": "13c7ca23bc887f674b66938394b0352506d448fe"}
    assert "Its run files are on another branch, claude/compassionate-bohr-l8ziz5 at commit 13c7ca23: the figures here come from a committed " \
           "record of the owner's measurement." in text
    assert "not in this repository" not in text
    # most prominent: directly under v4.3's own four-field figure
    assert lines[1].startswith("All four fields right") and lines[2].startswith("Like for like")
    assert (k, n, r["counterparty_misses"]["total"], r["counterparty_misses"]["rewritten_sales_invoices"], r["provider"]["transient_http_503"],
            r["provider"]["failed_documents"]) == (68, 116, 48, 40, 6, 0)
    assert r["status"] == "approved as a measurement, not VOID"
    # it is its own row: the rate-limited attempt stays VOID
    assert "20261210T034929Z" in r["provenance"] and "VOID" in r["provenance"]


@pytest.mark.parametrize("field,value", [("same_files_and_labels_as_run", "some-other-run"), ("status", "VOID")])
def test_a_baseline_record_that_is_not_like_for_like_is_refused(monkeypatch, tmp_path, field, value):
    r = json.loads(F.V3_BASELINE.read_text()); r[field] = value
    (tmp_path / "r.json").write_text(json.dumps(r)); monkeypatch.setattr(F, "V3_BASELINE", tmp_path / "r.json")
    with pytest.raises(F.Refused, match="not comparable"): F.measured()


def test_nothing_on_screen_claims_v43_is_better():
    text = " ".join(F.limits_lines(F.measured()) + F.NOT_SHOWN).lower()
    for phrase in ("better than", "improved", "improvement", "more accurate", "outperform", "level with", "beats", "as good as"):
        assert phrase not in text, phrase
    assert "the target moved; v3 did not regress" in text
    assert "neither is compared with the like-for-like pair above" in text
    assert "not been measured on the current files" not in text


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


# ------------------------------------------------------------------ the committed recording, and the demo replaying it
# Until the one recording is committed, these tests SKIP with this reason. They are not failures: there is nothing yet to check.
needs_recording = pytest.mark.skipif(not (F.RECORDING / "recording.json").exists(),
                                     reason="recording not made yet: artifacts/firm_demo/recording/recording.json is made once by scripts/record_firm_demo.py")


@needs_recording
def test_the_recording_is_one_attempt_on_the_official_endpoint_with_this_prompt_and_pack():
    lines = [json.loads(x) for x in (F.RECORDING / "attempts.jsonl").read_text().splitlines()]
    assert [x for x in lines if "started_utc" in x] == lines[:1] and lines[0]["attempt"] == 1 and lines[0]["fake"] is False
    rec = F.load_recording()
    assert rec["endpoint"] == "official" and rec["prompt"]["system_sha256"] == prompt.PROMPT_SHA256 and rec["pack"] == F.pack_hashes()
    assert set(rec["model"]["seen"]) <= {F.MODEL_ID}
    assert sorted(e["file"] for e in rec["files"]) == sorted(F.pack_hashes())
    assert [e["file"] for e in rec["files"] if "not_sent" in e] == ["supplier-order-form.docx"]     # refused by intake, never sent


@pytest.fixture(scope="module")
def replay(tmp_path_factory):
    out = tmp_path_factory.mktemp("replay")
    return F.demo(out, "replay")


@needs_recording
def test_the_limits_come_before_any_result(replay):
    text, html = replay["text"], replay["html"]
    assert text.index("WHAT HAS BEEN MEASURED") < text.index("WHAT THIS DEMO DOES NOT SHOW") < text.index("CLIENT ") < text.index("PRESENT:")
    assert "REPLAY of the one recorded reading" in text and "Draft prompt, not yet approved" in text
    assert html.index("data-limits") < html.index('id="h-checklist"')
    for line in F.limits_lines(replay["measured"]): assert report_escape(line) in html


def report_escape(s):
    from html import escape
    return escape(s)


@needs_recording
def test_the_replay_writes_the_same_screen_every_time(replay, tmp_path):
    again = F.demo(tmp_path, "replay")
    strip = lambda t: "\n".join(x for x in t.splitlines() if not x.startswith(("This replay took", "Report: ")))
    assert strip(again["text"]) == strip(replay["text"])


@needs_recording
def test_the_tally_states_whether_the_issuer_was_given_as_the_counterparty(replay):
    T, text = replay["tally"], replay["text"]
    assert len(T["sales"]) == 2
    if T["issuer_as_counterparty"]: assert "Issuer given as the counterparty on: " in text
    else: assert "Issuer given as the counterparty: on none of the 2 sales invoices" in text


def _mutated(tmp_path, change):
    rec = copy.deepcopy(F.load_recording())
    change(next(e for e in rec["files"] if e["file"] == "sales-invoice-HLB-0119-photo.jpg"))
    d = tmp_path / "rec"; d.mkdir()
    (d / "recording.json").write_text(json.dumps(rec))
    return F.demo(tmp_path / "out", "replay", rec_dir=d)


@needs_recording
def test_an_issuer_given_as_the_counterparty_is_named_next_to_the_document_and_in_the_tally(tmp_path):
    def swap(e):
        reply = json.loads(e["raw_reply"])
        reply["fields"]["counterparty"] = {"text": "Harbour Lane Bakery Ltd", "page": 1, "quote": "Supplier: Harbour Lane Bakery Ltd"}
        e["raw_reply"] = json.dumps(reply)
    r = _mutated(tmp_path, swap)
    assert r["tally"]["issuer_as_counterparty"] == ["sales-invoice-HLB-0119-photo.jpg"]
    assert "Issuer given as the counterparty on: sales-invoice-HLB-0119-photo.jpg." in r["text"]
    assert "sales-invoice-HLB-0119-photo.jpg: ERROR: the issuer was given as the counterparty" in r["text"]
    assert "issuer given as counterparty" in r["html"] and 'class="bad"' in r["html"]


@needs_recording
def test_a_provider_error_is_shown_as_not_read_and_sent_to_a_person(tmp_path):
    def fail(e):
        e.update(outcome="server_error", raw_reply=None)
    r = _mutated(tmp_path, fail)
    assert "sales-invoice-HLB-0119-photo.jpg: Not read: provider error." in r["text"]
    f = next(x for x in r["result"]["files"] if x.filename == "sales-invoice-HLB-0119-photo.jpg")
    assert f.verified is None and f.document.extraction_state == "failed_recoverable"


# ============================================================================================ the draft status, on the screen a prospect sees
PROSPECT_LINE = ("This demo ran on a draft of the prompt. The prompt has not been signed off by the product's own review step yet, so treat these "
                 "answers as a demo, not the released product.")
READER_LINE = ("Reader: prompt v4.3 (sha256 1c00bad3f2ac) on gemini-3.5-flash-lite. Draft prompt, not yet approved by the product's own approval "
               "gate.")
DEMO_REPLAY_STATEMENT = ("DEMO REPLAY APPROVAL, NOT A PRODUCT APPROVAL: for the v4.3 draft config (run 20261210T033204Z), given only in the "
                         "throwaway demo database scripts/build_sample_demo.py builds and deletes.")


def test_the_draft_status_is_on_the_rendered_screen_and_the_demo_approval_says_it_is_not_a_product_approval(replay):
    """Both halves, no exemption. The two agreed sentences, word for word, on the screen as rendered (the terminal text with its line wrapping
    undone, and the HTML report as a browser shows it), never read from the source constants; and the sample demo snapshot's approval
    details carry the demo-replay statement word for word. If either sentence is softened, or the statement is dropped, this fails."""
    from html import unescape
    flat = lambda t: " ".join(t.split())
    screen = flat(replay["text"])
    report = flat(unescape(re.sub(r"<[^>]+>", " ", replay["html"])))
    for where, text in (("screen", screen), ("report", report)):
        assert PROSPECT_LINE in text, f"{where}: the prospect-facing draft sentence is not on it word for word"
        assert READER_LINE in text, f"{where}: the reader line is not on it word for word"
        for old in ("A DRAFT prompt: not approved", "v4.3 is a draft prompt: it has not passed"):
            assert old not in text, f"{where}: the replaced wording is still on it: {old}"
    snap = json.loads((ROOT / "src" / "public" / "demo_snapshot" / "index.json").read_text())
    ap = snap["approval"]
    assert ap["statement"] == DEMO_REPLAY_STATEMENT
    assert ap["eval_run_id"] == "dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T033204Z" and ap["prompt_version"] == "v4.3"
    assert "No model is called in this build" in ap["note"] and "has not passed the product's own approval gate" in ap["note"]
