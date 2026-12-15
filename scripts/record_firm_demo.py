"""Record the firm demonstration's reading: the made-up pack read ONCE by prompt v4.3 on gemini-3.5-flash-lite, through the product's own intake
and the measured runs' request, retry policy and spacing. The demo replays this recording; nothing else writes it.

  python scripts/record_firm_demo.py                       the one real recording, into artifacts/firm_demo/recording/
  python scripts/record_firm_demo.py --fake OUT_DIR        a rehearsal against the stand-in provider on 127.0.0.1 (not a model), into OUT_DIR only

One recording, no re-records. Before its first call the recorder writes an attempt line to artifacts/firm_demo/recording/attempts.jsonl, and it
refuses to start if that file already exists. Whatever the reading says, errors included, is what the demo shows. A rate-limited or failed
recording is still the recording: its provider errors are shown as provider errors.

It refuses unless the pack, the prompt and the demo code are committed and unchanged (git), so the recording names the exact code it was made
with. The key comes from GEMINI_API_KEY in the environment (in a cloud session the egress proxy injects it); it is never written anywhere.

Exit codes: 0 recorded; 2 refused before any call; 1 something else failed (the attempt line stays: the one attempt was used)."""

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str((ROOT := pathlib.Path(__file__).resolve().parents[1]) / "src"))
sys.path.insert(1, str(ROOT / "tests"))
from extraction import prompt, providers
from sample_run import firm_demo as F
from sample_run import run

COMMITTED = [
    "artifacts/firm_demo/pack",
    "src/extraction/prompt.py",
    "src/extraction/providers.py",
    "src/sample_run",
    "scripts/record_firm_demo.py",
    "scripts/build_firm_demo_pack.py",
]


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def record(out: pathlib.Path, env: dict, fake: bool) -> dict:
    commit = git("rev-parse", "HEAD")
    dirty = git("status", "--porcelain", "--", *COMMITTED)
    if not fake and dirty:
        raise F.Refused(["Commit the pack and the demo code first; uncommitted changes in:", *dirty.splitlines()])
    attempts = out / "attempts.jsonl"
    if attempts.exists():
        raise F.Refused(
            [
                f"{attempts.relative_to(ROOT) if attempts.is_relative_to(ROOT) else attempts} exists: the one recording "
                "attempt has been used. There are no re-records."
            ]
        )
    M = F.measured()
    probs = F.preflight(M, None)
    if probs:
        raise F.Refused(probs)
    if not (env.get(F.KEY_ENV) or "").strip():
        raise F.Refused([f"{F.KEY_ENV} is not set: nothing was sent."])
    adapter = providers.adapter(F.CFG, env)
    endpoint = "official" if adapter.url == providers.OFFICIAL["gemini"] else "loopback_test"
    if not fake and endpoint != "official":
        raise F.Refused(["The recording must use the provider's official endpoint."])
    out.mkdir(parents=True, exist_ok=True)
    start = now()
    attempts.write_text(json.dumps({"attempt": 1, "started_utc": start, "commit": commit, "endpoint": endpoint, "fake": fake}) + "\n", encoding="utf-8")
    reader, t0 = F.LiveReader(adapter), time.monotonic()
    try:
        run.run(F.PACK / "checklist.yaml", F.PACK / "input", dt.datetime.now(dt.UTC).date(), read_file=reader)
    finally:
        adapter.close()
    seconds = time.monotonic() - t0
    calls = [a for e in reader.entries for a in e["attempts"]]
    seen = sorted({a["model_seen"] for a in calls if a["model_seen"]})
    pack = F.pack_hashes()
    read_names = {e["file"] for e in reader.entries}
    files = reader.entries + [{"file": n, "sha256": h, "not_sent": "refused by the intake checks"} for n, h in pack.items() if n not in read_names]
    rec = {
        "label": (
            "REHEARSAL against the stand-in provider on 127.0.0.1, not a model"
            if fake
            else f"The one recorded reading of the made-up firm demonstration pack by {F.MODEL_ID} (Gemini API), prompt {prompt.PROMPT_VERSION}. "
            "Made-up documents only; nothing else was sent."
        ),
        "recorded_utc_start": start,
        "recorded_utc_end": now(),
        "seconds": round(seconds, 1),
        "commit": commit,
        "endpoint": endpoint,
        "prompt": {"version": prompt.PROMPT_VERSION, "system_sha256": prompt.PROMPT_SHA256, "schema_version": prompt.SCHEMA_VERSION},
        "model": {"pinned": F.MODEL_ID, "seen": seen},
        "spacing_s": F.SPACING_S,
        "retry_policy": F.RETRY_POLICY,
        "request": "the product adapter's own request (extraction/providers.py GeminiAdapter): temperature 0, JSON reply, no output cap; "
        "text documents as their text layer between the frame markers, pictures and scans as the intake's released copy",
        "calls": len(calls),
        "provider_errors": sum(e.get("outcome") not in (None, "ok") for e in reader.entries),
        "tokens": {
            "input": sum(a["input_tokens"] or 0 for a in calls),
            "output": sum(a["output_tokens"] or 0 for a in calls),
            "calls_with_usage": sum(a["input_tokens"] is not None for a in calls),
        },
        "account_tier": "undetermined: the key is injected by the session's proxy and its Google project is not visible from the session",
        "pack": pack,
        "files": sorted(files, key=lambda e: e["file"]),
    }
    (out / "recording.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    with attempts.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"attempt": 1, "finished_utc": rec["recorded_utc_end"], "calls": rec["calls"], "provider_errors": rec["provider_errors"]}) + "\n")
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Record the firm demonstration's one reading.")
    ap.add_argument("--fake", type=pathlib.Path, default=None, metavar="OUT_DIR", help="rehearse against the stand-in provider, writing only to OUT_DIR")
    a = ap.parse_args(argv)
    try:
        if a.fake is not None:
            if a.fake.resolve() == F.RECORDING.resolve():
                print("REFUSED: a rehearsal never writes the real recording folder.", file=sys.stderr)
                return 2
            import fake_provider

            with fake_provider.FakeProvider() as fp:
                env = {F.KEY_ENV: "placeholder-for-the-stand-in-provider-not-a-key", "MDA_PROVIDER_URL_GEMINI": fp.url}
                rec = record(a.fake, env, fake=True)
        else:
            rec = record(F.RECORDING, dict(os.environ), fake=False)
    except (F.Refused, run.Refused) as ex:
        print("REFUSED: nothing was sent.\n" + "\n".join(f"  - {x}" for x in ex.lines), file=sys.stderr)
        return 2
    print(
        f"Recorded: {rec['calls']} provider calls, {rec['provider_errors']} provider errors, {rec['seconds']:.0f} s, "
        f"{rec['tokens']['input']} input and {rec['tokens']['output']} output tokens. Model seen: {', '.join(rec['model']['seen']) or 'none'}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
