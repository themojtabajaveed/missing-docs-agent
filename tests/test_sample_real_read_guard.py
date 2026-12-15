"""The cost guards of scripts/run_sample_real_read.py, tested offline against the stand-in provider on 127.0.0.1. No real key, no network.

Proves: (a) with tiny caps the run stops with budget_exhausted, no generation call passes a cap, and the ledger shows the reservations that
refused further calls; (b) with ample caps the run completes and every call reconciles (reserved >= actual, the released difference recorded,
thoughtsTokenCount counted as output); (c) in real mode a missing GEMINI_API_KEY exits 2 before any connection is opened."""

import json
import pathlib
import socket
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_sample_real_read.py"
DEMO_LABEL = "read by a fake provider"
KEYS = ("calls", "input_tokens", "output_tokens")


def run_fake(out: pathlib.Path, *caps: str) -> subprocess.CompletedProcess:
    # a bare environment: no keys, no proxy settings, nothing from the developer's shell
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(out), "--provider", "fake", *caps],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        env={"PATH": "/usr/bin:/bin"},
    )


def load(out: pathlib.Path, name: str) -> dict:
    return json.loads((out / name).read_text(encoding="utf-8"))


def check_labels(out: pathlib.Path):
    for p in out.iterdir():
        text = p.read_text(encoding="utf-8")
        assert DEMO_LABEL not in text, p.name
        assert "Guard test only" in text and "not a model" in text, p.name
    assert "DRAFT" in (out / "chase_draft.txt").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    out = tmp_path_factory.mktemp("tiny")
    r = run_fake(out, "--max-calls", "2")
    assert r.returncode == 3, r.stderr[-800:]
    return out, r.stdout


@pytest.fixture(scope="module")
def ample(tmp_path_factory):
    out = tmp_path_factory.mktemp("ample")
    r = run_fake(out)
    assert r.returncode == 0, r.stderr[-800:]
    return out, r.stdout


def test_a_tiny_call_cap_stops_the_run_and_the_ledger_shows_the_refusals(tiny):
    out, stdout = tiny
    led, calls = load(out, "budget_ledger.json"), load(out, "provider_calls.json")
    assert led["stop_reason"] == "budget_exhausted" and calls["stop_reason"] == "budget_exhausted" and "STOPPED" in stdout
    granted = [e for e in led["entries"] if e["decision"] == "granted"]
    refused = [e for e in led["entries"] if e["decision"] == "refused"]
    assert len(granted) == 2 and calls["requests"] == 2, "exactly the capped number of generation calls went out"
    assert refused and refused[0]["reason"] == "budget_exhausted" and refused[0]["refused_because"][0].startswith("calls: 2 committed + 1 wanted > cap 2")
    assert all(e["reason"] == "budget_exhausted" for e in refused[1:]), "once stopped, every later reservation is refused"
    assert calls["count_tokens_requests"] == 3, "counted for the refused call, never again after the stop"
    assert all(led["totals"]["committed"][k] <= led["caps"][k] for k in KEYS) and led["totals"]["outstanding"] == dict.fromkeys(KEYS, 0)
    outcomes = [d["outcome"] for d in calls["per_document"]]
    assert outcomes[:2] == ["ok", "ok"] and set(outcomes[2:]) == {"budget_exhausted"}
    raw = load(out, "provider_raw.json")["exchanges"]
    assert sum(1 for x in raw if x["endpoint"] == "generateContent") == 2
    check_labels(out)


def test_a_tiny_input_cap_refuses_before_any_generation_call(tmp_path):
    out = tmp_path / "o"
    r = run_fake(out, "--max-input-tokens", "10")
    assert r.returncode == 3, r.stderr[-800:]
    led, calls = load(out, "budget_ledger.json"), load(out, "provider_calls.json")
    assert calls["requests"] == 0 and calls["count_tokens_requests"] == 1
    assert not [e for e in led["entries"] if e["decision"] == "granted"]
    first = led["entries"][0]
    assert first["exact_input_tokens"] > 10 and first["refused_because"][0].startswith("input_tokens: 0 committed")
    assert led["totals"]["spent"] == dict.fromkeys(KEYS, 0)


def test_b_ample_caps_complete_and_every_call_reconciles(ample):
    out, stdout = ample
    led, calls = load(out, "budget_ledger.json"), load(out, "provider_calls.json")
    assert led["stop_reason"] is None and "STOPPED" not in stdout
    assert led["caps"] == {"calls": 15, "input_tokens": 20000, "output_tokens": 8000} and led["max_output_tokens_per_call"] == 1024
    granted = [e for e in led["entries"] if e["decision"] == "granted"]
    assert len(granted) == calls["requests"] == 5 and all(d["outcome"] == "ok" for d in calls["per_document"])
    raw = {x["reading"]: x for x in load(out, "provider_raw.json")["exchanges"] if x["endpoint"] == "generateContent"}
    for e in granted:
        assert e["state"] == "reconciled" and e["request"]["generation_config"]["maxOutputTokens"] == 1024
        assert e["reserved"] == {"calls": 1, "input_tokens": e["exact_input_tokens"], "output_tokens": 1024}
        u = raw[e["reading"]]["usage"]
        assert u["thoughtsTokenCount"] > 0, "the stand-in reports thinking, so the guard must count it"
        assert e["actual"] == {"calls": 1, "input_tokens": u["promptTokenCount"], "output_tokens": u["candidatesTokenCount"] + u["thoughtsTokenCount"]}
        for k in KEYS:
            assert e["reserved"][k] >= e["actual"][k], (e["seq"], k)
            assert e["released"][k] == e["reserved"][k] - e["actual"][k], (e["seq"], k)
        assert not e["overrun"]
    t = led["totals"]
    for k in KEYS:
        assert t["spent"][k] == sum(e["actual"][k] for e in granted)
        assert t["released"][k] == sum(e["released"][k] for e in granted)
    assert t["outstanding"] == dict.fromkeys(KEYS, 0) and t["released"]["output_tokens"] > 0
    assert calls["request_paths"] == ["/models/gemini-3.5-flash-lite:countTokens", "/models/gemini-3.5-flash-lite:generateContent"]
    names = sorted(p.name for p in out.iterdir())
    assert names == sorted(
        [
            "MANIFEST.txt",
            "budget_ledger.json",
            "chase_draft.txt",
            "checklist.json",
            "documents.json",
            "provider_calls.json",
            "provider_raw.json",
            "report.html",
            "review_queue.json",
            "review_queue.txt",
        ]
    )
    assert load(out, "review_queue.json")["queue"][0]["draft"] == "made, awaiting approval, not sent"
    assert "DRAFT · NOT SENT" in (out / "chase_draft.txt").read_text(encoding="utf-8")
    check_labels(out)


def test_c_real_mode_without_a_key_exits_2_before_any_connection(monkeypatch, tmp_path, capsys):
    sys.path[:0] = [str(ROOT / "scripts")]
    import run_sample_real_read as real

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    opened = []

    def connect(self, addr):
        opened.append(addr)
        raise OSError("blocked by the test: no connection may be opened")

    monkeypatch.setattr(socket.socket, "connect", connect)
    out = tmp_path / "never"
    assert real.main([str(out), "--provider", "real"]) == 2
    assert opened == [] and not out.exists()
    err = capsys.readouterr().err
    assert "REFUSED" in err and "GEMINI_API_KEY is not set" in err and "\u2014" not in err


def test_c_real_mode_refuses_caps_above_the_defaults(monkeypatch, tmp_path):
    sys.path[:0] = [str(ROOT / "scripts")]
    import run_sample_real_read as real

    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key-the-run-must-refuse-before-using-it")
    monkeypatch.setattr(socket.socket, "connect", lambda self, addr: (_ for _ in ()).throw(OSError("blocked by the test")))
    assert real.main([str(tmp_path / "never"), "--provider", "real", "--max-calls", "16"]) == 2
    assert not (tmp_path / "never").exists()
