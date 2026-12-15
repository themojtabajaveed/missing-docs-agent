"""The firm demonstration: a folder of MADE-UP documents in; what is present, what is missing and what needs a human look out, with the
measured limits of the reader printed before any result.

  PYTHONPATH=src python -m sample_run.firm_demo [--out DIR]        (make firm-demo)        REPLAY: no network, no key, no cost
  PYTHONPATH=src python -m sample_run.firm_demo --live [--out DIR] (make firm-demo LIVE=1) reads the pack again with Gemini (made-up data only)

What decides anything is the product's own code, unchanged: the intake checks and text reading in the sandbox, the strict reply parser, the
evidence verifier, the direction rule, the checklist engine and the chase composer (sample_run.run). The reader is prompt v4.3 on
gemini-3.5-flash-lite: in REPLAY mode, its ONE recorded reading of this pack (artifacts/firm_demo/recording/, made once by
scripts/record_firm_demo.py and never re-recorded); in LIVE mode, a fresh reading, written under outputs/ and never over the recording.

Honesty rules this module keeps (each has a test in tests/test_firm_demo.py):
  - every measured number is read at run time from the committed evaluation reports, or, for the like-for-like v3 baseline, from the
    committed record of the owner's measurement (its run files are not in the repository); none is typed in here
  - it refuses to run if the prompt in this code, the prompt the measurement ran and the prompt of the recording are not the same prompt
  - it refuses any file whose sha256 is not in the pack, so live mode cannot send anything but the made-up pack
  - the pack tally compares what was read with what each document actually says (artifacts/firm_demo/pack/answer_key.json), with the same
    comparison code as the evaluation, and prints every error it finds, including an issuer given as the counterparty
  - it adds no check of its own: nothing here changes what the product decides"""

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import sys
import textwrap
import time

import product
from evalkit.metrics import field_outcome, norm_name
from evalkit.v3 import to_v2
from extraction import prompt, providers
from requirements import direction
from requirements.engine import long_date

from . import report, run

ROOT = pathlib.Path(__file__).resolve().parents[2]
PACK = ROOT / "artifacts" / "firm_demo" / "pack"
RECORDING = ROOT / "artifacts" / "firm_demo" / "recording"
V43_RUN = ROOT / "evals" / "m4" / "runs" / "dev_v1__v3__gemini-gemini-3.5-flash-lite__20261210T033204Z"
V3_RUN = ROOT / "evals" / "m4" / "runs" / "dev_v1__v3__gemini-gemini-3.5-flash-lite__20261012T130040Z"
V3_BASELINE = ROOT / "evals" / "m4" / "recorded" / "v3_on_rewritten_dev_v1.json"
DEFAULT_OUT = ROOT / "outputs" / "firm_demo"
MODEL_ID = "gemini-3.5-flash-lite"
KEY_ENV = "GEMINI_API_KEY"
CFG = providers.ModelConfig("firm-demo", "gemini", MODEL_ID, KEY_ENV, supports_pdf=True, supports_images=True)
SPACING_S = 7.0  # seconds between provider calls, as in the measured runs
TRANSIENT = ("rate_limited", "server_error", "timeout", "network")
RETRY_POLICY = "one retry, only for a rate limit, a server error, a timeout or a network error, and only when the wait asked for is 60 s or less (2 s when none is asked): the measured runs' policy (evalkit/v3.py)"
FOUR = ("doc_type", "date", "total", "counterparty")
FIELD_WORDS = {"doc_type": "kind", "date": "date", "total": "total", "counterparty": "other party", "issuer": "issuer"}
KIND_WORDS = {
    "sales_invoice": "sales invoice",
    "purchase_invoice": "purchase invoice",
    "purchase_receipt": "receipt",
    "bank_statement": "bank statement",
    "credit_note": "credit note",
    "other": "not a business document",
}
DIRECTION_WORDS = {"outgoing": "issued by the client", "incoming": "addressed to the client", "undetermined": "undetermined", "not_directed": "not an invoice"}
BANNER = f"{product.NAME} firm demonstration · made-up documents for a made-up business · nothing is sent to anyone"


class Refused(Exception):
    def __init__(self, lines):
        super().__init__("\n".join(lines))
        self.lines = lines


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def pct(k: int, n: int) -> str:
    return f"{100 * k / n:.1f}%"


def pack_hashes(pack: pathlib.Path = PACK) -> dict:
    return {p.name: sha(p.read_bytes()) for p in sorted((pack / "input").iterdir()) if p.is_file() and not p.name.startswith(".")}


# ------------------------------------------------------------------ the measured numbers, read from the committed reports
def measured() -> dict:
    a = json.loads((V43_RUN / "report.json").read_text())
    m = a["metrics"]
    b = json.loads((V3_RUN / "report.json").read_text())
    c = json.loads((V3_RUN / "rescore_dev_v1_manifest_v2.json").read_text())
    runa = json.loads((V43_RUN / "run.json").read_text())
    failed = [f for f in m["failures"] if f["status"] == "failed"]
    statuses = {}
    for line in (V43_RUN / "raw.jsonl").read_text().splitlines():
        row = json.loads(line)
        if any(f["id"] == row.get("id") for f in failed):
            statuses[row["id"]] = [e.get("http_status") for e in row.get("events", [])]
    ocr = m["by_category"]["ocr_noise"]
    r = json.loads(V3_BASELINE.read_text())
    labels = runa["dataset"]["content_sha256"][:16]
    man = json.loads((ROOT / "data" / "eval" / "manifests" / "history" / f"{runa['dataset']['name']}@{labels}.json").read_text())
    approved = [d for ch in man["label_changes"] for d in ch.get("rewritten_documents") or [] if d.get("decided_by")]
    wrong = [
        w
        for w, ok in (
            ("it names another run", r["same_files_and_labels_as_run"] == a["meta"]["run_id"]),
            ("its label set is not the v4.3 run's", r["dataset"]["content_sha256"] == runa["dataset"]["content_sha256"]),
            ("its file count is not the v4.3 run's", r["dataset"]["samples"] == m["counts"]["manifest_total"]),
            ("its readable count is not the v4.3 run's", r["all_four_fields"]["of"] == m["counts"]["expected_extract"]),
            ("it is not approved as a measurement", r["status"].startswith("approved")),
        )
        if not ok
    ]
    if wrong:
        raise Refused([f"Refused: the like-for-like v3 record ({V3_BASELINE.name}) is not comparable: " + "; ".join(wrong) + "."])
    # where its run files are: the measurement index's own row for it (evals/m4/measurements.json, files_on), never typed in
    rows = [
        x
        for x in json.loads((ROOT / "evals" / "m4" / "measurements.json").read_text())["rows"]
        if x["prompt"] == "v3"
        and x["manifest_sha256"] == r["dataset"]["content_sha256"]
        and x.get("files_on")
        and (x["numerator"], x["denominator"]) == (r["all_four_fields"]["correct"], r["all_four_fields"]["of"])
    ]
    if len(rows) != 1:
        raise Refused([f"Refused: the measurement index has {len(rows)} rows for the like-for-like v3 run, not one naming where its files are."])
    return {
        "v43": {
            "run": a["meta"]["run_id"],
            "date": a["meta"]["created_utc"][:10],
            "prompt": a["meta"]["prompt"],
            "model": a["meta"]["model_ids"],
            "labels": labels,
            "approved_rewrites": len(approved),
            "total": m["counts"]["manifest_total"],
            "readable": m["counts"]["expected_extract"],
            "refused_ok": m["counts"]["expected_unsupported_handled_correctly"],
            "four": m["all_fields"]["correct"],
            "ci": m["all_fields"]["end_to_end_ci95"],
            "silent": m["review"]["silent_errors"],
            "auto": m["review"]["auto_accepted"],
            "to_person": m["review"]["needs_review"],
            "provider_errors": len(failed),
            "provider_statuses": statuses,
            "ocr": (ocr["all_fields_correct"], ocr["n"]),
            "issuer": (m["issuer_extra"]["correct"], m["issuer_extra"]["labelled"]),
            "problem_called_fine": m["issues"]["issue_missed_as_none"]["count"],
        },
        "v3": {
            "run": b["meta"]["run_id"],
            "date": b["meta"]["created_utc"][:10],
            "prompt": b["meta"]["prompt"],
            "stored": (b["metrics"]["all_fields"]["correct"], b["metrics"]["counts"]["expected_extract"]),
            "stored_labels": c["original_labels"]["content_sha256"][:16],
            "corrected": (c["metrics"]["all_fields"]["correct"], c["metrics"]["counts"]["expected_extract"]),
            "corrected_labels": c["scored_against"]["content_sha256"][:16],
            "corrected_on": c["label_changes"][0]["decided_on"],
        },
        "v3_same": {
            "four": (r["all_four_fields"]["correct"], r["all_four_fields"]["of"]),
            "files": r["dataset"]["samples"],
            "cp_misses": r["counterparty_misses"]["total"],
            "cp_sales": r["counterparty_misses"]["rewritten_sales_invoices"],
            "s503": r["provider"]["transient_http_503"],
            "files_on": rows[0]["files_on"],
            "run": rows[0]["run_id"],
            "failed": r["provider"]["failed_documents"],
            "approved_on": r["approved_on"],
        },
    }


def limits_lines(M: dict) -> list[str]:
    """The measured limits, in the words shown on screen. Every number comes from measured()."""
    a, b, s = M["v43"], M["v3"], M["v3_same"]
    lo, hi = (round(100 * x) for x in a["ci"])
    err = "; ".join(f"HTTP {', '.join(str(s) for s in st)}" for st in a["provider_statuses"].values()) or "no reply"
    return [
        f"Test set: {a['total']} made-up documents (sales invoices, purchase invoices, receipts and some junk). {a['readable']} can be read; "
        f"the other {a['total'] - a['readable']} are unreadable on purpose and were all refused correctly. Bank statements are not in it.",
        f"All four fields right (kind, date, total, other party): {a['four']} of {a['readable']} readable test documents "
        f"({pct(a['four'], a['readable'])}, 95% range {lo}-{hi}%), on label set {a['labels']}. Prompt v4.3, one run, "
        f"{long_date(dt.date.fromisoformat(a['date']))}.",
        f"Like for like, on these same {s['files']} files and this same label set ({a['labels']}, in which the owner approved the "
        f"{a['approved_rewrites']} rewritten sales invoices and their new labels): the product's current prompt, "
        f"v3, {s['four'][0]} of {s['four'][1]} ({pct(*s['four'])}); prompt v4.3, {a['four']} of {a['readable']}. {s['cp_sales']} of v3's "
        f"{s['cp_misses']} other-party misses are the rewritten sales invoices, where v3 named the client as the other party: v3 has no issuer "
        "field, so it cannot follow the new convention. The target moved; v3 did not regress.",
        f"That v3 run: {s['s503']} transient provider errors (HTTP 503), each answered by the one built-in retry, {s['failed']} failed documents. "
        f"Approved as a measurement by the owner on {long_date(dt.date.fromisoformat(s['approved_on']))}. Its run files are on another branch, "
        f"{s['files_on']['branch']} at commit {s['files_on']['commit'][:8]}: the figures here come from a committed record of the owner's measurement.",
        f"Silent errors (accepted with no person, but wrong): {a['silent']}, out of the {a['auto']} documents the product would have accepted "
        f"without a person. {a['auto']} is a small number.",
        f"Provider errors: {a['provider_errors']} of {a['readable']} documents in the v4.3 run (label set {a['labels']}) got no reading at all "
        f"(the provider answered {err}). "
        f"It counts as wrong in the {a['four']}. In this demo a provider error shows as “not read: provider error” and goes to a person.",
        f"Sent to a person: {a['to_person']} of {a['total']} ({pct(a['to_person'], a['total'])}). That is the real workload, by design.",
        f"Weakest: OCR-damaged text, {a['ocr'][0]} of {a['ocr'][1]} right: damaged names are copied as printed.",
        f"Who issued it (an extra field): {a['issuer'][0]} of {a['issuer'][1]}.",
        "Pictures and scans: a value read from a picture or a scan cannot be checked against the document's text, so such a document always goes to a person.",
        f"The product's current prompt (v3), one run, {long_date(dt.date.fromisoformat(b['date']))}, on an OLDER version of these files: "
        f"{b['stored'][0]} of {b['stored'][1]} on the labels as they stood then (label set {b['stored_labels']}); "
        f"{b['corrected'][0]} of {b['corrected'][1]} on the same replies scored after two junk-document labels were corrected on "
        f"{long_date(dt.date.fromisoformat(b['corrected_on']))} (label set {b['corrected_labels']}). The two are on different label sets, so they "
        "are not compared with each other.",
        "Those two October figures come from older files and other label sets, so neither is compared with the like-for-like pair above.",
        "This demo ran on a draft of the prompt. The prompt has not been signed off by the product's own review step yet, so treat these answers as a demo, not the released product.",
        "All of it: made-up documents, labels written by the generator (the sales-invoice labels approved by the owner), one run each, the held-out "
        "set never run, the Gemini account tier undetermined.",
    ]


NOT_SHOWN = [
    "Real documents or a real firm: none has been run. This demo reads only the made-up pack and refuses any other file.",
    "Automatic acceptance: nothing is accepted automatically. Every document, even one that passes every check, waits for a person.",
    "Sending: the chase email is a DRAFT. This demo cannot send email.",
    "Documents laid out differently: the pack follows the measured test documents' layout (a heading naming the kind, Supplier and Billed-to "
    "lines). Other layouts are unmeasured.",
    "Accuracy on this pack: twelve documents prove nothing about accuracy. The measured figures above are the evidence; the pack tally below "
    "only shows what happened to these twelve.",
]


# ------------------------------------------------------------------ reading: live (the recorder and --live) or replayed
class LiveReader:
    """The pinned v4.3 config on the official endpoint, with the measured runs' retry policy and spacing. One entry per file it reads."""

    def __init__(self, adapter, spacing=SPACING_S, sleep=time.sleep, clock=time.monotonic):
        self.adapter, self.spacing, self.sleep, self.clock = adapter, spacing, sleep, clock
        self.entries, self._last = [], None

    def _pace(self):
        if self._last is not None:
            wait = self.spacing - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)
        self._last = self.clock()

    def __call__(self, r: run.FileResult):
        text = r.pages is not None
        user = prompt.frame(r.pages)
        if r.pages is not None:
            doc, sent = providers.Document(r.pages, None, None, len(r.pages)), user.encode("utf-8")
        elif r.released is not None:
            doc, sent = providers.Document(None, r.released, r.mime, r.n_pages), r.released
        else:
            raise ValueError(f"{r.filename}: neither a text layer nor a released copy to read")  # run.read_folder passes accepted files only
        attempts: list[dict] = []
        e: dict[str, object] = {
            "file": r.filename,
            "sha256": r.sha256,
            "sent_form": "text_layer" if text else "file",
            "mime_sent": "text/plain" if text else r.mime,
            "sent_sha256": sha(sent),
            "attempts": attempts,
            "outcome": None,
            "raw_reply": None,
        }
        for attempt in range(2):
            self._pace()
            res = self.adapter.call(prompt.SYSTEM, user, doc, timeout=45)
            attempts.append(
                {
                    "outcome": res.outcome,
                    "http_status": res.http_status,
                    "model_seen": res.model_seen,
                    "latency_ms": res.latency_ms,
                    "input_tokens": res.input_tokens,
                    "output_tokens": res.output_tokens,
                    "detail": res.detail[:160],
                }
            )
            if res.outcome in TRANSIENT and attempt == 0 and (res.retry_after or 0) <= 60:
                self.sleep(res.retry_after if res.retry_after is not None else 2.0)
                continue
            break
        e["outcome"] = res.outcome
        if res.outcome == "ok":
            e["raw_reply"] = res.reply
        self.entries.append(e)
        return res.reply if res.outcome == "ok" else None


def replay_reader(rec: dict):
    by = {e["sha256"]: e for e in rec["files"] if "outcome" in e}

    def read(r: run.FileResult):
        e = by.get(r.sha256)
        if e is None:
            raise Refused([f"{r.filename}: no recorded reading for this file (sha256 {r.sha256[:12]}). The pack and the recording differ."])
        return e["raw_reply"]

    return read


def load_recording(rec_dir: pathlib.Path = RECORDING) -> dict:
    f = rec_dir / "recording.json"
    if not f.exists():
        raise Refused([f"No recording at {f.relative_to(ROOT)}. It is made once, by scripts/record_firm_demo.py."])
    return json.loads(f.read_text(encoding="utf-8"))


def preflight(M: dict, rec: dict | None, pack: pathlib.Path = PACK) -> list[str]:
    """Why the demo must not run, if anything: a prompt that is not the measured one, or a pack that is not the recorded one."""
    probs = []
    if M["v43"]["prompt"]["system_sha256"] != prompt.PROMPT_SHA256 or M["v43"]["prompt"]["version"] != prompt.PROMPT_VERSION:
        probs.append(
            f"The prompt in this code ({prompt.PROMPT_VERSION}, {prompt.PROMPT_SHA256[:12]}) is not the one the printed measurement ran "
            f"({M['v43']['prompt']['version']}, {M['v43']['prompt']['system_sha256'][:12]}). The measured figures would describe another prompt."
        )
    if rec is not None:
        if rec["prompt"]["system_sha256"] != prompt.PROMPT_SHA256:
            probs.append(f"The recording was made with prompt {rec['prompt']['system_sha256'][:12]}, not this code's {prompt.PROMPT_SHA256[:12]}.")
        if rec["pack"] != pack_hashes(pack):
            probs.append("The pack's files are not the ones that were recorded (names or sha256 differ).")
    return probs


def guard_pack(folder: pathlib.Path, pack: pathlib.Path = PACK) -> None:
    """Only the made-up pack: every file in the folder must be a pack file, byte for byte."""
    allowed = set(pack_hashes(pack).values())
    stray = [p.name for p in sorted(folder.iterdir()) if p.is_file() and not p.name.startswith(".") and sha(p.read_bytes()) not in allowed]
    if stray:
        raise Refused([f"{n}: not a file of the made-up demonstration pack. This demo reads nothing else." for n in stray])


# ------------------------------------------------------------------ what was read, against what each document says
def checked(c):
    return c.value_text if c.status == "verified" else None


def readings(result: dict, key: dict) -> list[dict]:
    client = result["definition"].client
    names_ = (client, *result["definition"].aliases)
    out = []
    for f in result["files"]:
        k = key["documents"].get(f.filename, {})
        row = {
            "file": f,
            "key": k,
            "form": "refused" if not f.accepted else "text" if f.pages is not None else ("scan" if f.kind == "pdf" else "picture"),
            "pred": None,
            "outcomes": {},
            "errors": [],
            "issuer_as_counterparty": False,
            "direction": None,
            "scored": False,
        }
        if not f.accepted or k.get("expect_refused"):
            out.append(row)
            continue
        if f.verified is not None:
            row["pred"] = to_v2(f.parsed, f.verified, client)
            by = {c.name: c for c in f.verified.candidates}
            row["checked"] = {n: by[n].status == "verified" for n in ("issuer", "addressed_to", "counterparty")}
            _, row["direction"] = direction.derive(f.verified.doc_type, checked(by["issuer"]), checked(by["addressed_to"]), names_)
        if k.get("measured_kind") is False:
            out.append(row)
            continue
        row["scored"] = True
        p, answered = row["pred"] or {}, row["pred"] is not None
        for fld in FOUR:
            row["outcomes"][fld] = field_outcome(fld, k.get(fld), p.get(fld), answered)
        row["outcomes"]["issuer"] = field_outcome("counterparty", k.get("issuer"), p.get("issuer"), answered)
        for fld in (*FOUR, "issuer"):
            if row["outcomes"][fld] in ("wrong_value", "missed", "hallucinated", "no_prediction"):
                row["errors"].append((fld, k.get(fld), p.get(fld) if answered else None, row["outcomes"][fld]))
        cp, iss, true_cp = p.get("counterparty"), k.get("issuer"), k.get("counterparty")
        if cp and iss and true_cp and norm_name(iss) != norm_name(true_cp) and norm_name(cp) == norm_name(iss):
            row["issuer_as_counterparty"] = True
        out.append(row)
    return out


def right(row, fld):
    return row["outcomes"].get(fld) in ("correct_value", "correct_null")


def tally(rows) -> dict:
    s = [r for r in rows if r["scored"]]
    return {
        "docs": len(s),
        "four": sum(all(right(r, f) for f in FOUR) for r in s),
        "issuer_docs": sum(r["key"].get("issuer") is not None for r in s),
        "issuer": sum(right(r, "issuer") for r in s if r["key"].get("issuer") is not None),
        "issuer_as_counterparty": [r["file"].filename for r in s if r["issuer_as_counterparty"]],
        "sales": [r for r in s if r["key"].get("doc_type") == "sales_invoice"],
        "not_scored": [r["file"].filename for r in rows if not r["scored"] and r["file"].accepted and not r["key"].get("expect_refused")],
    }


def doc_notes(rows, provider_failed: set) -> dict:
    """The lines shown first on a document's card: a provider error, and every way the reading differs from what the document says."""
    notes = {}
    for r in rows:
        f, lines = r["file"], []
        if f.filename in provider_failed:
            lines.append("Not read: provider error. The provider gave no reading for this file, so a person reads it.")
        if r["issuer_as_counterparty"]:
            lines.append(
                f"ERROR: the issuer was given as the counterparty. The document is billed to {r['key']['counterparty']}; the reading gave "
                f"{r['pred']['counterparty']}, who issued it. A person reads this document anyway, because it is a picture or a scan, "
                "but the error is the reader's."
                if r["form"] != "text"
                else f"ERROR: the issuer was given as the counterparty. The document is billed to {r['key']['counterparty']}; the reading gave "
                f"{r['pred']['counterparty']}, who issued it."
            )
        for fld, truth, got, how in r["errors"]:
            if fld == "counterparty" and r["issuer_as_counterparty"]:
                continue
            if how == "no_prediction":
                continue
            lines.append(f"Read wrong ({FIELD_WORDS[fld]}): the document says {show(fld, truth)}; the reading gave {show(fld, got)}.")
        if lines:
            notes[f.id] = lines
    return notes


def show(fld, v) -> str:
    if v is None:
        return "nothing"
    if fld == "doc_type":
        return KIND_WORDS.get(v, v)
    if fld == "date":
        return long_date(dt.date.fromisoformat(v))
    if fld == "total":
        return f"£{v:,.2f}"
    return f"“{v}”"


# ------------------------------------------------------------------ the screen
def wrap(text: str, indent: str = "  ", first: str | None = None, width: int = 110) -> str:
    return textwrap.fill(text, width=width, initial_indent=first if first is not None else indent, subsequent_indent=indent + "  ")


def sections(result: dict) -> dict:
    """Present / missing / needs a human look, from the engine's checklist and the report's own grouping of each file."""
    cl = result["checklist"]
    groups = report.classify(result["files"], cl)
    present = [g for g in groups if g["group"] == "matched"]
    look = [g for g in groups if g["group"] in ("person", "wrong_period", "unread", "unsupported", "duplicate")]
    missing = [it for it in cl["items"] if it["state"] == "missing"]
    return {"groups": groups, "present": present, "look": look, "missing": missing, "items": cl["items"]}


def mode_line(mode: str, rec: dict | None, M: dict) -> list[str]:
    reader = (
        f"Reader: prompt {prompt.PROMPT_VERSION} (sha256 {prompt.PROMPT_SHA256[:12]}) on {MODEL_ID}. Draft prompt, not yet approved by the "
        "product's own approval gate."
    )
    if mode == "replay":
        if rec is None:
            raise ValueError("a replay needs its recording")
        if rec.get("endpoint") != "official":
            return [f"REHEARSAL: {rec['label']}. Nothing here is a model's reading.", reader]
        when = long_date(dt.date.fromisoformat(rec["recorded_utc_start"][:10]))
        return [
            f"REPLAY of the one recorded reading of this pack, made on {when} (commit {rec['commit'][:10]}), {rec['calls']} provider calls. "
            "Nothing is sent now: no network, no key, no cost.",
            reader,
        ]
    return [f"LIVE: this pack read just now by {MODEL_ID} on the Gemini API. Made-up documents only.", reader]


def terminal(result, rows, T, S, M, mode, rec, notes, out_path, timing) -> str:
    L = [
        "=" * 110,
        BANNER,
        "=" * 110,
        *[wrap(x, "", "") for x in mode_line(mode, rec, M)],
        "",
        "WHAT HAS BEEN MEASURED (read from the committed evaluation reports and a committed record of the owner's measurement, not typed in)",
    ]
    L += [wrap(x, "  ", "  - ") for x in limits_lines(M)]
    L += ["", "WHAT THIS DEMO DOES NOT SHOW"] + [wrap(x, "  ", "  - ") for x in NOT_SHOWN]
    cl, defn = result["checklist"], result["definition"]
    L += ["", f"CLIENT  {defn.client} (made up) · {cl['template']['title']} · {cl['period']['text']} · {len(result['files'])} documents", ""]
    L += ["PRESENT: matches a checklist item and waits for a person to accept it (nothing is accepted automatically)"]
    L += [wrap(f"{g['file'].filename}: " + " ".join([*notes.get(g["file"].id, []), *g["lines"]]), "    ", "  - ") for g in S["present"]] or ["  - nothing"]
    L += ["", "MISSING"]
    L += [
        wrap(f"{it['label']}: " + it["explanation"] + (f" Asked for in the chase DRAFT: {it['request']}." if it.get("request") else ""), "    ", "  - ")
        for it in S["missing"]
    ] or ["  - nothing is missing outright"]
    L += ["", "NEEDS A HUMAN LOOK"]
    for g in S["look"]:
        f = g["file"]
        L.append(wrap(f"{f.filename}: " + " ".join([*notes.get(f.id, []), *g["lines"]]), "    ", "  - "))
    unclear = [it for it in S["items"] if it["state"] == "unclear"]
    L += [wrap(f"Checklist item “{it['label']}”: " + it["explanation"], "    ", "  - ") for it in unclear]
    L += ["", "WHO ISSUED IT, WHO IT IS BILLED TO (as read; ✓ = checked against the document's own text)"]
    for r in rows:
        f, p = r["file"], r["pred"]
        if not f.accepted or p is None:
            continue
        ck = r.get("checked", {})
        tick = lambda n, ck=ck: "✓" if ck.get(n) else "not checked"
        L.append(
            wrap(
                f"{f.filename} [{r['form']}]: read as {KIND_WORDS.get(p['doc_type'], p['doc_type'])}; issued by {p.get('issuer') or 'nothing read'} "
                f"({tick('issuer')}); billed to {p.get('addressed_to') or 'nothing read'} ({tick('addressed_to')}); other party "
                f"{p.get('counterparty') or 'nothing read'} ({tick('counterparty')}); direction: {DIRECTION_WORDS.get(r['direction'], r['direction'])}.",
                "    ",
                "  - ",
            )
        )
    L += ["", "ON THIS PACK (what was read, against what each made-up document actually says; the evaluation's own comparison code)"]
    L.append(
        wrap(
            f"All four fields right: {T['four']} of {T['docs']} documents of the measured kinds. Issuer right: {T['issuer']} of {T['issuer_docs']}. "
            "Twelve documents prove nothing about accuracy; the measured figures are above.",
            "    ",
            "  - ",
        )
    )
    ia = T["issuer_as_counterparty"]
    L.append(
        wrap(
            ("Issuer given as the counterparty on: " + ", ".join(ia) + ".")
            if ia
            else f"Issuer given as the counterparty: on none of the {len(T['sales'])} sales invoices, nor any other document.",
            "    ",
            "  - ",
        )
    )
    errs = [(r["file"].filename, n) for r in rows for n in notes.get(r["file"].id, []) if n.startswith(("Read wrong", "ERROR"))]
    L += [wrap(f"{fn}: {n}", "    ", "  - ") for fn, n in errs] or ["  - No field read differs from what the documents say."]
    if T["not_scored"]:
        L.append(wrap("Not scored, because no document of its kind is in the measured test set: " + ", ".join(T["not_scored"]) + ".", "    ", "  - "))
    L += ["", f"Report: {out_path}   ·   Chase email: {'DRAFT, NOT SENT' if result['draft'] else 'none (nothing missing outright)'}", timing, "=" * 110]
    return "\n".join(L) + "\n"


def top_html(result, rows, T, M, mode, rec, notes) -> str:
    e = report.e
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)

    def row_html(r):
        f, p, ck = r["file"], r["pred"], r.get("checked", {})
        if not f.accepted:
            return ""
        if p is None:
            return f'<tr><td>{e(f.filename)}</td><td>{e(r["form"])}</td><td colspan="5">no reading</td></tr>'
        cell = lambda v, n: f"{e(v or 'nothing read')}{'' if ck.get(n) else ' (not checked)'}"
        bad = ' class="bad"' if r["issuer_as_counterparty"] else ""
        return (
            f'<tr data-reading="{e(f.filename)}"><td>{e(f.filename)}</td><td>{e(r["form"])}</td><td>{e(KIND_WORDS.get(p["doc_type"], p["doc_type"]))}</td>'
            f"<td>{cell(p.get('issuer'), 'issuer')}</td><td>{cell(p.get('addressed_to'), 'addressed_to')}</td>"
            f"<td{bad}>{cell(p.get('counterparty'), 'counterparty')}{' · issuer given as counterparty' if r['issuer_as_counterparty'] else ''}</td>"
            f"<td>{e(DIRECTION_WORDS.get(r['direction'], r['direction'] or ''))}</td></tr>"
        )

    ia = T["issuer_as_counterparty"]
    errs = [f"{r['file'].filename}: {n}" for r in rows for n in notes.get(r["file"].id, []) if n.startswith(("Read wrong", "ERROR"))]
    tally_items = [
        f"All four fields right: {T['four']} of {T['docs']} documents of the measured kinds. Issuer right: {T['issuer']} of {T['issuer_docs']}. "
        "Twelve documents prove nothing about accuracy; the measured figures above are the evidence.",
        ("Issuer given as the counterparty on: " + ", ".join(ia) + ".")
        if ia
        else f"Issuer given as the counterparty: on none of the {len(T['sales'])} sales invoices, nor any other document.",
        *(errs or ["No field read differs from what the documents say."]),
    ]
    if T["not_scored"]:
        tally_items.append("Not scored, because no document of its kind is in the measured test set: " + ", ".join(T["not_scored"]) + ".")
    return f"""<section class="wrap sr-section" aria-labelledby="h-mode"><div class="sr-limits" data-limits>
<h2 id="h-mode">Read this first</h2>
{"".join(f"<p><strong>{e(x)}</strong></p>" for x in mode_line(mode, rec, M))}
<h3>What has been measured</h3><ul>{li(limits_lines(M))}</ul>
<p class="src">Read at run time from {e(str(V43_RUN.relative_to(ROOT)))}/report.json and {e(str(V3_RUN.relative_to(ROOT)))}/report.json and rescore_dev_v1_manifest_v2.json, and the like-for-like v3 figures from {e(str(V3_BASELINE.relative_to(ROOT)))}, the owner's record of run {e(M["v3_same"]["run"])}, whose files are on another branch, {e(M["v3_same"]["files_on"]["branch"])} at commit {e(M["v3_same"]["files_on"]["commit"][:8])}. Nothing here is typed in.</p>
<h3>What this demo does not show</h3><ul>{li(NOT_SHOWN)}</ul>
</div></section>
<section class="wrap sr-section" aria-labelledby="h-read"><h2 id="h-read">Who issued it, who it is billed to</h2>
<p class="sr-note">As read. “Not checked” means the value could not be confirmed against the document's own text: always so for a picture or a scan.
Direction is the product's own rule, from the checked issuer and addressee only.</p>
<div class="sr-scroll"><table class="sr-table"><thead><tr><th>File</th><th>Read from</th><th>Kind read</th><th>Issued by</th><th>Billed to</th><th>Other party</th><th>Direction</th></tr></thead>
<tbody>{"".join(row_html(r) for r in rows)}</tbody></table></div></section>
<section class="wrap sr-section" aria-labelledby="h-tally"><h2 id="h-tally">On this pack</h2>
<p class="sr-note">What was read, against what each made-up document actually says (artifacts/firm_demo/pack/answer_key.json), with the evaluation's own comparison code.</p>
<ul class="sr-checks" data-tally>{li(tally_items)}</ul></section>
"""


def demo(out: pathlib.Path, mode: str = "replay", pack: pathlib.Path = PACK, rec_dir: pathlib.Path = RECORDING, env=os.environ) -> dict:
    t0 = time.monotonic()
    M = measured()
    rec = load_recording(rec_dir) if mode == "replay" else None
    probs = preflight(M, rec, pack)
    if probs:
        raise Refused(probs)
    guard_pack(pack / "input", pack)
    key = json.loads((pack / "answer_key.json").read_text(encoding="utf-8"))
    live = None
    if rec is not None:  # mode "replay": the recording is loaded exactly then
        today, read_file = dt.date.fromisoformat(rec["recorded_utc_start"][:10]), replay_reader(rec)
        entries = rec["files"]
    else:
        if not (env.get(KEY_ENV) or "").strip():
            raise Refused([f"{KEY_ENV} is not set: nothing was sent. Set it in this shell for the one run."])
        adapter = providers.adapter(CFG, env)
        if adapter.url != providers.OFFICIAL["gemini"]:
            raise Refused(["Live mode reads only through the provider's official endpoint."])
        live, today = LiveReader(adapter), dt.datetime.now(dt.UTC).date()
        read_file, entries = live, live.entries  # the reader appends to this list as the run reads
    try:
        result = run.run(pack / "checklist.yaml", pack / "input", today, read_file=read_file)
    finally:
        if live is not None:
            live.adapter.close()
    failed = {x["file"] for x in entries if x.get("outcome") not in (None, "ok")}
    rows = readings(result, key)
    T = tally(rows)
    S = sections(result)
    notes = doc_notes(rows, failed)
    out.mkdir(parents=True, exist_ok=True)
    html = report.build(result, top_html=top_html(result, rows, T, M, mode, rec, notes), notes=notes, title="Firm demonstration")
    (out / "report.html").write_text(html, encoding="utf-8")
    if live is not None:
        (out / "live_reading.json").write_text(
            json.dumps({"note": "a LIVE reading; never the recording", "files": live.entries}, indent=1) + "\n", encoding="utf-8"
        )
    took = time.monotonic() - t0
    rec_took = f" The recorded live reading took {rec['seconds']:.0f} s for {rec['calls']} provider calls." if rec else ""
    timing = f"This {'replay' if mode == 'replay' else 'live run'} took {took:.0f} s.{rec_took}"
    text = terminal(result, rows, T, S, M, mode, rec, notes, out / "report.html", timing)
    (out / "screen.txt").write_text(text, encoding="utf-8")
    return {"text": text, "result": result, "rows": rows, "tally": T, "sections": S, "notes": notes, "measured": M, "html": html}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sample_run.firm_demo", description="The firm demonstration, on the made-up pack only.")
    ap.add_argument("--out", type=pathlib.Path, default=None)
    ap.add_argument("--live", action="store_true", help="read the pack again with Gemini, instead of replaying the one recorded reading")
    a = ap.parse_args(argv)
    mode = "live" if a.live else "replay"
    out = a.out or (DEFAULT_OUT if mode == "replay" else ROOT / "outputs" / "firm_demo_live")
    try:
        r = demo(out, mode)
    except (Refused, run.Refused) as ex:
        print("REFUSED: the demonstration did not run.", file=sys.stderr)
        for line in ex.lines:
            print(f"  - {line}", file=sys.stderr)
        return 2
    sys.stdout.write(r["text"])
    return 1 if mode == "live" and r["tally"]["issuer_as_counterparty"] else 0


if __name__ == "__main__":
    sys.exit(main())
