"""The firm sample pack read ONCE by the real Gemini free tier, through the product's own chain, under hard per-call cost guards.

  python scripts/run_sample_real_read.py [OUT_DIR] [--provider real|fake] [--max-calls N] [--max-input-tokens N] [--max-output-tokens N]
  (default OUT_DIR: outputs/sample_real_read, git-ignored; default provider: real; the key comes from GEMINI_API_KEY at run time, never a file)

The same pack (artifacts/firm_sample_run), the same chain and the same output files as scripts/run_sample_demonstration.py, whose helpers it
imports unchanged. The one difference is the reader: providers.adapter for the pinned config gemini-free-tier (gemini-3.5-flash-lite) against
the provider's official endpoint, with no loopback override. The demonstration and every product file are untouched.

The cost guards, per generation call (nothing reaches the provider without passing all of them):
  1  the exact request body is built by the adapter's own code, with generationConfig.maxOutputTokens = 1024 (thinking plus output together)
  2  its input tokens are counted exactly with the provider's countTokens endpoint, for that same body
  3  the budget ledger reserves (exact input) input tokens, 1024 output tokens and one call, against MAX_CALLS = 15,
     MAX_INPUT_TOKENS = 20000 and MAX_OUTPUT_TOKENS = 8000; a reservation that would pass any cap stops the run (budget_exhausted)
  4  the guarded transport sends only the body that was counted and reserved; anything else is refused locally, without a call
  5  after the call, actual usage from usageMetadata (promptTokenCount, candidatesTokenCount, thoughtsTokenCount; absent counts as 0) is
     charged and the unused part of the reservation is released; a call with no reply keeps its whole reservation (it may have been billed)
The chain's own limits stay as the demonstration has them: at most 2 calls and the default deadline per document.

Written next to the report: budget_ledger.json (every reservation, refusal, reconciliation and release) and provider_raw.json (every raw
provider reply, with usage including thoughtsTokenCount). A failed or refused call is a recorded result, not a crash.

--provider fake points the same code at the stand-in provider in tests/fake_provider.py on 127.0.0.1 (extended here, by import, to answer
countTokens and to report thoughtsTokenCount), so the guards can be tested offline. Its outputs say so; they never claim a model read anything.

Exit codes: 0 the run completed; 3 the cost guard stopped the run (outputs and ledger written); 2 refused before any call (no key, a cap above
its default in real mode, or the sample run's own refusal); 1 the document sandbox could not run."""

import argparse
import copy
import dataclasses
import datetime as dt
import hashlib
import json
import os
import pathlib
import sys
import types

sys.path.insert(0, str((ROOT := pathlib.Path(__file__).resolve().parents[1]) / "src"))
sys.path.insert(1, str(ROOT / "tests"))
sys.path.insert(2, str(ROOT / "scripts"))
import fake_provider  # the existing stand-in provider, loopback only
import httpx
import run_sample_demonstration as demo  # its pack, output helpers and text formats, unchanged

from evalkit.v3 import KEY_ENV as V3_KEY_ENV  # the repository's convention for the Gemini key
from extraction import chain, prompt, providers
from intake.sandbox import SandboxError
from requirements.engine import long_date
from sample_run import report, run

PACK = demo.PACK
DEFAULT_OUT = ROOT / "outputs" / "sample_real_read"
MODEL_ID = "gemini-3.5-flash-lite"
KEY_ENV = V3_KEY_ENV["gemini"]  # GEMINI_API_KEY
REAL_CFG = providers.ModelConfig("gemini-free-tier", "gemini", MODEL_ID, KEY_ENV)
FAKE_KEY_ENV = "SAMPLE_REAL_READ_FAKE_KEY"
FAKE_CFG = providers.ModelConfig("fake-provider", "gemini", MODEL_ID, FAKE_KEY_ENV)

MAX_CALLS, MAX_INPUT_TOKENS, MAX_OUTPUT_TOKENS = 15, 20000, 8000  # run-wide caps; in real mode they can be lowered, never raised
MAX_OUTPUT_PER_CALL = 1024  # generationConfig.maxOutputTokens on every generation call
CHAIN_MAX_CALLS = 2  # per document, as in the demonstration
LOCAL_REFUSAL = "x-local-cost-guard"  # header on a refusal made here, without any call to the provider
assert KEY_ENV == "GEMINI_API_KEY"


def labels(mode: str, day: dt.date) -> str:
    when = long_date(day)
    if mode == "real":
        return (
            f"Sample data: made-up documents for a made-up business, read by {MODEL_ID} on the Gemini API free tier, in one run on {when}. "
            "Not a client record. Nothing is sent to a client or anyone else: the documents went only to the Gemini API, and the chase is a DRAFT."
        )
    return (
        f"Guard test only: made-up documents for a made-up business, answered by the stand-in provider in tests/fake_provider.py on 127.0.0.1 "
        f"(not a model), in one run on {when}. Not a client record. Nothing is sent: the chase is a DRAFT."
    )


class Ledger:
    """The run's budget. Every reservation is an entry; the totals never pass a cap, because a reservation that would is refused first."""

    KEYS = ("calls", "input_tokens", "output_tokens")

    def __init__(self, max_calls: int, max_input: int, max_output: int):
        self.caps = {"calls": max_calls, "input_tokens": max_input, "output_tokens": max_output}
        self.outstanding = dict.fromkeys(self.KEYS, 0)  # reserved and not yet reconciled
        self.spent = dict.fromkeys(self.KEYS, 0)  # charged after reconciliation (or kept, when no reply came back)
        self.released = dict.fromkeys(self.KEYS, 0)
        self.entries, self.stop_reason = [], None

    def committed(self) -> dict:
        return {k: self.spent[k] + self.outstanding[k] for k in self.KEYS}

    def _entry(self, reading: int, **kw) -> dict:
        e = {"seq": len(self.entries) + 1, "reading": reading, **kw}
        self.entries.append(e)
        return e

    def refuse(self, reading: int, reason: str, because: list, exact_input=None) -> None:
        self._entry(reading, decision="refused", reason=reason, refused_because=because, exact_input_tokens=exact_input, committed_at_refusal=self.committed())
        if self.stop_reason is None:
            self.stop_reason = reason

    def reserve(self, reading: int, exact_input: int) -> dict | None:
        want = {"calls": 1, "input_tokens": exact_input, "output_tokens": MAX_OUTPUT_PER_CALL}
        c = self.committed()
        over = [f"{k}: {c[k]} committed + {want[k]} wanted > cap {self.caps[k]}" for k in self.KEYS if c[k] + want[k] > self.caps[k]]
        if over:
            self.refuse(reading, "budget_exhausted", over, exact_input)
            return None
        for k in self.KEYS:
            self.outstanding[k] += want[k]
        return self._entry(reading, decision="granted", exact_input_tokens=exact_input, reserved=want, state="reserved")

    def settle(self, e: dict, actual: dict | None, note: str) -> None:
        """actual None: no reply, so the whole reservation stays charged. Otherwise charge actual and release the rest (an overrun is charged too)."""
        if e.get("state") != "reserved":
            return
        for k in self.KEYS:
            self.outstanding[k] -= e["reserved"][k]
        charge = dict(e["reserved"]) if actual is None else actual
        rel = {k: max(0, e["reserved"][k] - charge[k]) for k in self.KEYS}
        for k in self.KEYS:
            self.spent[k] += charge[k]
            self.released[k] += rel[k]
        e.update(
            state="reconciled" if actual is not None else "kept_no_reply",
            actual=actual,
            charged=charge,
            released=rel,
            note=note,
            overrun={k: charge[k] - e["reserved"][k] for k in self.KEYS if charge[k] > e["reserved"][k]},
            committed_after=self.committed(),
        )

    def unused(self, e: dict, note: str) -> None:
        """The reservation was never sent (refused locally, or the adapter did not send): release all of it."""
        if e.get("state") != "reserved":
            return
        zero = dict.fromkeys(self.KEYS, 0)
        self.settle(e, zero, note)
        e["state"] = "released_not_sent"

    def to_json(self, label: str, mode: str, count_requests: int) -> dict:
        return {
            "label": label,
            "mode": mode,
            "caps": self.caps,
            "max_output_tokens_per_call": MAX_OUTPUT_PER_CALL,
            "chain_max_calls_per_document": CHAIN_MAX_CALLS,
            "stop_reason": self.stop_reason,
            "totals": {"spent": self.spent, "released": self.released, "outstanding": self.outstanding, "committed": self.committed()},
            "count_tokens_requests": count_requests,
            "reconcile_rule": "actual input = promptTokenCount; actual output = candidatesTokenCount + thoughtsTokenCount; absent counts as 0",
            "entries": self.entries,
        }


def usage_of(reply) -> dict:
    u = (reply.get("usageMetadata") or {}) if isinstance(reply, dict) else {}
    n = lambda k: int(u.get(k) or 0)
    return {"calls": 1, "input_tokens": n("promptTokenCount"), "output_tokens": n("candidatesTokenCount") + n("thoughtsTokenCount"), "usage_metadata": u}


class _Capture:
    def post(self, url, headers=None, json=None, timeout=None):
        self.url, self.body = url, json


def exact_body(adapter, doc: providers.Document) -> tuple[str, dict]:
    """The request the adapter is about to send, built by the adapter's own _post (shared by import, never rewritten here), plus the output cap."""
    probe = types.SimpleNamespace(cfg=adapter.cfg, url=adapter.url, _key="", _client=_Capture())
    type(adapter)._post(probe, prompt.SYSTEM, prompt.frame(doc.pages), doc, 45.0)
    body = copy.deepcopy(probe._client.body)
    body.setdefault("generationConfig", {})["maxOutputTokens"] = MAX_OUTPUT_PER_CALL
    return probe._client.url, body


class Guard(httpx.BaseTransport):
    """The adapter's transport. It reserves before the chain's call (reserve(), the chain's own hook) and lets through only the body reserved."""

    def __init__(self, ledger: Ledger, base_url: str, key: str, inner: httpx.BaseTransport):
        self.ledger, self.base, self.key, self.inner = ledger, base_url, key, inner
        self.counter = httpx.Client(transport=inner, follow_redirects=False)
        self.pending, self.reading, self.raw, self.paths = None, 0, [], set()
        self.generate_requests = self.count_requests = 0

    def _path(self, url) -> str:
        return httpx.URL(url).path.removeprefix(httpx.URL(self.base).path.rstrip("/"))

    def _raw(self, **kw):
        self.raw.append({"seq": len(self.raw) + 1, "reading": self.reading, **kw})

    def count_tokens(self, body: dict) -> tuple[int | None, str]:
        url = f"{self.base}/models/{MODEL_ID}:countTokens"
        req = {"generateContentRequest": {"model": f"models/{MODEL_ID}", **body}}
        self.count_requests += 1
        self.paths.add(self._path(url))
        try:
            r = self.counter.post(url, headers={"x-goog-api-key": self.key}, json=req, timeout=30.0)
        except httpx.HTTPError as ex:
            self._raw(endpoint="countTokens", status=None, error=type(ex).__name__)
            return None, f"countTokens failed: {type(ex).__name__}"
        try:
            reply = r.json()
        except ValueError:
            reply = r.text[:4000]
        self._raw(endpoint="countTokens", status=r.status_code, reply=reply)
        n = reply.get("totalTokens") if isinstance(reply, dict) else None
        if r.status_code != 200 or not isinstance(n, int) or n < 0:
            return None, f"countTokens gave HTTP {r.status_code} without a usable totalTokens"
        return n, ""

    def reserve(self, body: dict) -> bool:
        """The chain's reserve() hook, called before each of its calls. False ends the document (and, once stopped, the run) with budget_exhausted."""
        if self.pending is not None:
            self.ledger.unused(self.pending[0], "the adapter did not send this call")
            self.pending = None
        if self.ledger.stop_reason is not None:
            self.ledger.refuse(self.reading, self.ledger.stop_reason, [f"the run was already stopped ({self.ledger.stop_reason})"])
            return False
        n, why = self.count_tokens(body)
        if n is None:
            self.ledger.refuse(self.reading, "count_tokens_failed", [why])
            return False
        e = self.ledger.reserve(self.reading, n)
        if e is None:
            return False
        self.pending = (e, body)
        return True

    def _refuse_locally(self, request, why: str) -> httpx.Response:
        self._raw(endpoint="generateContent", status=None, refused_locally=why)
        return httpx.Response(
            400, headers={LOCAL_REFUSAL: "refused"}, json={"error": {"message": f"refused locally by the cost guard, no call made: {why}"}}, request=request
        )

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if not request.url.path.endswith(f"/models/{MODEL_ID}:generateContent"):
            return self._refuse_locally(request, f"unexpected path {request.url.path}")
        pending, self.pending = self.pending, None
        if pending is None:
            return self._refuse_locally(request, "no reservation for this call")
        e, body = pending
        try:
            sent = json.loads(request.content)
        except ValueError:
            sent = None
        if not isinstance(sent, dict):
            self.ledger.unused(e, "refused: unreadable request body")
            return self._refuse_locally(request, "unreadable request body")
        sent.setdefault("generationConfig", {})["maxOutputTokens"] = MAX_OUTPUT_PER_CALL
        if sent != body:
            self.ledger.unused(e, "refused: body differs from the counted one")
            return self._refuse_locally(request, "the body differs from the one counted")
        headers = [(k, v) for k, v in request.headers.raw if k.lower() not in (b"content-length", b"transfer-encoding")]
        out = httpx.Request(request.method, request.url, headers=headers, content=json.dumps(body).encode("utf-8"), extensions=request.extensions)
        self.generate_requests += 1
        self.paths.add(self._path(request.url))
        e["request"] = {"sha256": hashlib.sha256(out.content).hexdigest(), "bytes": len(out.content), "generation_config": body.get("generationConfig")}
        try:
            r = self.inner.handle_request(out)
        except httpx.HTTPError as ex:
            self.ledger.settle(e, None, f"no reply ({type(ex).__name__}): the whole reservation stays charged")
            self._raw(endpoint="generateContent", status=None, error=type(ex).__name__)
            raise
        try:
            raw = b"".join(r.iter_raw())
        finally:
            r.close()
        peek = httpx.Response(r.status_code, headers=r.headers, content=raw)
        try:
            reply = peek.json()
        except ValueError:
            reply = peek.text[:4000]
        u = usage_of(reply)
        self.ledger.settle(e, {k: u[k] for k in Ledger.KEYS}, f"HTTP {r.status_code}")
        self._raw(endpoint="generateContent", status=r.status_code, reply=reply, usage=u["usage_metadata"])
        return httpx.Response(r.status_code, headers=r.headers, content=raw, request=request, extensions=r.extensions)

    def close(self):
        self.counter.close()
        self.inner.close()


def fake_count(body: dict) -> int:
    """The stand-in's token count: deterministic, and the same for countTokens and generateContent on the same body."""
    return len(json.dumps(body, sort_keys=True, ensure_ascii=False)) // 4


class CountingHandler(fake_provider.Handler):
    """The existing stand-in, plus countTokens and a thoughtsTokenCount in usageMetadata. Its generateContent answers are its own, unchanged."""

    def do_POST(self):
        if not self.path.endswith(":countTokens"):
            return super().do_POST()
        body = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"null")
        self.server.owner.requests.append({"path": self.path, "headers": {}, "body": body, "key_ok": True})
        gcr = dict((body or {}).get("generateContentRequest") or {})
        gcr.pop("model", None)
        self._send(200, {"totalTokens": fake_count(gcr)})

    def _wrap(self, gemini, model, text):
        out = fake_provider.Handler._wrap(gemini, model, text)
        if gemini:
            out["usageMetadata"] = {
                "promptTokenCount": fake_count(self.server.owner.requests[-1]["body"] or {}),
                "candidatesTokenCount": 40,
                "thoughtsTokenCount": 25,
            }
        return out


class CountingFake(fake_provider.FakeProvider):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.httpd.RequestHandlerClass = CountingHandler


def attempt_json(a) -> dict:
    return dataclasses.asdict(a)


def build(out: pathlib.Path, mode: str, caps: tuple, key: str, fake_url: str | None = None) -> dict:
    day = dt.datetime.now(dt.UTC).date()
    label = labels(mode, day)
    cfg = REAL_CFG if mode == "real" else FAKE_CFG
    # an explicit environment: in real mode no URL override can reach the adapter, so it can only talk to the official endpoint
    env = {KEY_ENV: key} if mode == "real" else {FAKE_KEY_ENV: key, f"MDA_PROVIDER_URL_{cfg.provider.upper()}": fake_url}
    ledger = Ledger(*caps)
    base = providers.base_url(cfg.provider, env)
    if mode == "real" and base != providers.OFFICIAL["gemini"]:
        raise SystemExit("real mode must use the official endpoint")
    guard = Guard(ledger, base, key, httpx.HTTPTransport())  # an explicit transport: no proxy from the environment
    adapter = providers.adapter(cfg, env, transport=guard)
    per_doc, started = [], dt.datetime.now(dt.UTC).isoformat(timespec="seconds")

    def read(pages, client_names):
        guard.reading += 1
        doc = providers.Document(pages, None, None, len(pages))
        _, body = exact_body(adapter, doc)
        attempts = []
        res = chain.run([adapter], doc, reserve=lambda c: guard.reserve(body), record=attempts.append, max_calls=CHAIN_MAX_CALLS)
        if guard.pending is not None:
            ledger.unused(guard.pending[0], "the adapter did not send this call")
            guard.pending = None
        per_doc.append({"reading": guard.reading, "outcome": "ok" if res.ok else res.reason, "attempts": [attempt_json(a) for a in attempts]})
        return res.raw if res.ok else None

    result = None
    try:
        result = run.run(PACK / "checklist.yaml", PACK / "input", day, read=read)
    finally:
        adapter.close()
        if ledger.stop_reason:  # the label never claims more reading than happened
            label += f" The cost guard stopped this run early ({ledger.stop_reason}), so some documents were not read."
        side = {
            "budget_ledger.json": demo.dump(
                {
                    **ledger.to_json(label, mode, guard.count_requests),
                    "started_utc": started,
                    "finished_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                }
            ),
            "provider_raw.json": demo.dump({"label": label, "note": "every provider reply as received; the key is never recorded", "exchanges": guard.raw}),
        }
        if result is not None or guard.raw or ledger.entries:  # the ledger and the raw replies are kept whatever happened after a call
            out.mkdir(parents=True, exist_ok=True)
            for name, text in side.items():
                (out / name).write_text(text, encoding="utf-8")

    readable = [f for f in result["files"] if f.accepted and not f.duplicate_of and f.pages is not None]
    assert len(readable) == len(per_doc), "one reading per readable document"
    for f, d in zip(readable, per_doc, strict=False):
        d["file"] = f.filename
    row = demo.queue_row(result)
    banner = f'<p class="demo-banner sr-banner" role="note" data-banner>{report.e(report.BANNER)}</p>'
    html = report.build(result)
    assert html.count(banner) == 2
    html = html.replace(banner, banner + f'\n<p class="demo-banner sr-banner" role="note" data-read-by>{report.e(label)}</p>')
    relabel = lambda text: text.replace(demo.LABEL, label, 1)
    where = (
        f"the Gemini API at {base}, model {MODEL_ID}, free tier"
        if mode == "real"
        else "the stand-in provider (tests/fake_provider.py, extended for countTokens) on 127.0.0.1, not a model"
    )
    files = {
        "report.html": html,
        "checklist.json": demo.dump({"label": label, "checklist": result["checklist"]}),
        "documents.json": demo.dump({"label": label, "documents": demo.documents(result["files"])}),
        "review_queue.json": demo.dump({"label": label, "queue": [row]}),
        "review_queue.txt": relabel(demo.queue_text(row)),
        "chase_draft.txt": relabel(demo.draft_text(result["draft"])),
        "provider_calls.json": demo.dump(
            {
                "label": label,
                "provider": where,
                "config": {"id": cfg.id, "wire_format": cfg.provider, "model_id": cfg.model_id},
                "requests": guard.generate_requests,
                "count_tokens_requests": guard.count_requests,
                "request_paths": sorted(guard.paths),
                "max_output_tokens_per_call": MAX_OUTPUT_PER_CALL,
                "stop_reason": ledger.stop_reason,
                "per_document": per_doc,
            }
        ),
    }
    for name, text in files.items():
        assert demo.LABEL not in text and "read by a fake provider" not in text, name
        (out / name).write_text(text, encoding="utf-8")
    names = sorted([*files, *side])
    pack = {
        f"pack/{p.relative_to(PACK).as_posix()}": hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted([PACK / "checklist.yaml", *(PACK / "input").iterdir()])
        if p.is_file()
    }
    manifest = [label, "", "sha256 of every output file, then of the sample pack it was made from", ""]
    manifest += [f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}" for n in names]
    manifest += [f"{h}  {n}" for n, h in pack.items()]
    (out / "MANIFEST.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    return {
        "out": out,
        "files": sorted([*names, "MANIFEST.txt"]),
        "row": row,
        "ledger": ledger,
        "requests": guard.generate_requests,
        "count_requests": guard.count_requests,
    }


def cap(text: str) -> int:
    v = int(text)
    if v < 0:
        raise argparse.ArgumentTypeError("a cap is a whole number, 0 or more")
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The sample pack read once by gemini-3.5-flash-lite on the free tier, under hard cost guards.")
    ap.add_argument("out", nargs="?", type=pathlib.Path, default=DEFAULT_OUT)
    ap.add_argument("--provider", choices=("real", "fake"), default="real")
    ap.add_argument("--max-calls", type=cap, default=MAX_CALLS)
    ap.add_argument("--max-input-tokens", type=cap, default=MAX_INPUT_TOKENS)
    ap.add_argument("--max-output-tokens", type=cap, default=MAX_OUTPUT_TOKENS)
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    caps = (a.max_calls, a.max_input_tokens, a.max_output_tokens)
    if a.provider == "real":
        key = (os.environ.get(KEY_ENV) or "").strip()
        if not key:
            print(
                f"REFUSED: {KEY_ENV} is not set, so nothing was sent to any provider and nothing was written. Set it in this shell for the one run "
                "(never in a file in the repository) and run again.",
                file=sys.stderr,
            )
            return 2
        if any(c > d for c, d in zip(caps, (MAX_CALLS, MAX_INPUT_TOKENS, MAX_OUTPUT_TOKENS), strict=False)):
            print(
                f"REFUSED: in real mode the caps can be lowered, never raised above {MAX_CALLS} calls, {MAX_INPUT_TOKENS} input tokens and "
                f"{MAX_OUTPUT_TOKENS} output tokens. Nothing was sent.",
                file=sys.stderr,
            )
            return 2
    try:
        if a.provider == "real":
            r = build(a.out, "real", caps, key)
        else:
            with CountingFake() as fake:
                r = build(a.out, "fake", caps, "placeholder-for-the-stand-in-provider-not-a-key", fake.url)
    except run.Refused as ex:
        print("REFUSED: nothing was sent to the provider.\n" + "\n".join(f"  - {x}" for x in ex.lines), file=sys.stderr)
        return 2
    except SandboxError as ex:
        print(f"FAILED: the document sandbox could not run ({ex}). The budget ledger, if any call was made, is in {a.out}.", file=sys.stderr)
        return 1
    led = r["ledger"]
    who = f"{MODEL_ID} (Gemini API free tier)" if a.provider == "real" else "the stand-in provider on 127.0.0.1 (not a model)"
    print(f"Written to {r['out']} ({len(r['files'])} files). {r['requests']} generation calls and {r['count_requests']} countTokens calls to {who}.")
    print(
        f"Budget: spent {led.spent['calls']} calls, {led.spent['input_tokens']} input tokens and {led.spent['output_tokens']} output tokens "
        f"(caps {led.caps['calls']}, {led.caps['input_tokens']}, {led.caps['output_tokens']}); released {led.released['output_tokens']} unused output tokens."
    )
    print(
        f'Review queue: {r["row"]["client"]}, {(r["row"]["lane"] or r["row"]["group"]).replace("_", " ")}, shown as "{r["row"]["chip"]}". '
        f"Chase draft: {r['row']['draft']}."
    )
    if led.stop_reason:
        print(f"STOPPED by the cost guard: {led.stop_reason}. Documents not read are marked as needing a person. See budget_ledger.json.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
