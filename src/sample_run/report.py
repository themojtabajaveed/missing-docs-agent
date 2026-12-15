"""The sample run's report: ONE self-contained HTML file to open locally. It loads nothing from anywhere: the public site's own stylesheet
(public/static/public.css) is inlined with its fonts as data, and there is no script. Every value from a document is escaped.

The banner BANNER is shown at the top and the bottom of the report and, when printed, at the top of every page. The chase draft is marked
DRAFT and NOT SENT wherever it appears; this kit has no way to send it."""

import base64
import pathlib
import re
from html import escape as e

import brand
import product
from intake.formats import REASONS
from requirements.engine import ENGINE_VERSION, PROBLEM_TEXT, long_date

BANNER = "Sample run on fictional or anonymised examples. Not a client record. Nothing is sent."
SRC = pathlib.Path(__file__).resolve().parents[1]
CSS = SRC / "public" / "static" / "public.css"
FONTS = SRC / "api" / "static" / "review" / "fonts"
STATE = {
    "complete": ("Complete", "green"),
    "missing": ("Missing", "red"),
    "unclear": ("Needs a person", "amber"),
    "not_applicable": ("Not applicable", "grey"),
    "waived": ("Waived", "grey"),
}
GROUPS = (
    ("matched", "Matches a checklist item", "green"),
    ("wrong_period", "Wrong period", "amber"),
    ("person", "Needs a person", "amber"),
    ("duplicate", "Duplicate", "grey"),
    ("unread", "Could not be read", "amber"),
    ("unsupported", "Unsupported, not read", "red"),
    ("unused", "Not used by this checklist", "grey"),
)
OFFICE_ZIP = (".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm", ".odt", ".ods")
TYPE_TEXT = {
    "bank_statement": "bank statement",
    "sales_invoice": "sales invoice",
    "purchase_invoice": "purchase invoice",
    "purchase_receipt": "receipt",
    "credit_note": "credit or debit note",
    "other": "not recognised",
}
FIELD_TEXT = {
    "document_date": "Date",
    "total": "Total",
    "issuer": "Issued by",
    "counterparty": "Other party",
    "addressed_to": "Addressed to",
    "period_start": "Period from",
    "period_end": "Period to",
}
REPORT_CSS = """
.sr-banner { position: sticky; top: 0; z-index: 5; font-weight: 600; }
.sr-head { padding-top: var(--s6); padding-bottom: var(--s4); }
.sr-head .brand-mark { display: inline-block; height: 1rem; width: auto; vertical-align: -.15em; margin-right: .2rem; }
.sr-meta { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: var(--s1) var(--s4); margin: var(--s4) 0 0; font-size: var(--t-small); }
.sr-meta dt { color: var(--muted); } .sr-meta dd { margin: 0; overflow-wrap: anywhere; }
.sr-section { padding-top: var(--s6); padding-bottom: var(--s2); }
.sr-section > h2 { margin-bottom: var(--s3); }
.sr-note { max-width: var(--measure); margin: var(--s3) 0 var(--s4); padding: var(--s2) var(--s3); background: var(--card); border: 1px solid var(--rule);
           border-left: 3px solid var(--accent); border-radius: 0 var(--radius) var(--radius) 0; font-size: var(--t-small); color: var(--ink-2); }
.sr-list { list-style: none; padding: 0; margin: 0; display: grid; gap: var(--s3); }
.sr-list > li { margin: 0; }
.sr-card { background: var(--card); border: 1px solid var(--rule-strong); border-radius: var(--radius); padding: var(--s4); }
.sr-card h3 { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--s2) var(--s3); margin: 0 0 var(--s2); overflow-wrap: anywhere; }
.sr-card p { margin: 0 0 var(--s2); color: var(--ink-2); } .sr-card p:last-child { margin-bottom: 0; }
.chip { display: inline-block; font-family: var(--sans); font-size: .8125rem; font-weight: 600; line-height: 1.3; padding: .1rem .55rem; border-radius: 999px;
        border: 1px solid currentColor; white-space: nowrap; }
.chip.green { color: var(--green); background: var(--green-soft); } .chip.red { color: var(--red); background: var(--red-soft); }
.chip.amber { color: #6e4a00; background: #fbefd4; } .chip.grey { color: var(--muted); background: var(--paper-2); }
.sr-fields { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .15rem var(--s3); margin: var(--s2) 0 0; font-size: var(--t-small); }
.sr-fields dt { color: var(--muted); } .sr-fields dd { margin: 0; overflow-wrap: anywhere; }
.sr-draft { position: relative; background: var(--card); border: 2px dashed var(--red); border-radius: var(--radius); padding: var(--s5) var(--s4) var(--s4); overflow: hidden; }
.sr-draft-mark { display: inline-block; margin: 0 0 var(--s3); padding: .15rem .7rem; border: 2px solid var(--red); border-radius: 4px; color: var(--red);
                 font-weight: 600; letter-spacing: .12em; }
.sr-draft dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .15rem var(--s3); margin: 0 0 var(--s3); font-size: var(--t-small); }
.sr-draft dt { color: var(--muted); } .sr-draft dd { margin: 0; overflow-wrap: anywhere; }
.sr-draft pre { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; font: inherit; font-size: .9375rem; line-height: 1.55; color: var(--ink);
                background: var(--paper); border: 1px solid var(--rule); border-radius: 6px; padding: var(--s3); }
.sr-card p.sr-flag { color: var(--red); font-weight: 600; }
.sr-limits { background: var(--card); border: 2px solid var(--ink); border-radius: var(--radius); padding: var(--s4); max-width: 52rem; }
.sr-limits h2 { margin-top: 0; } .sr-limits ul { padding-left: 1.2rem; margin: 0 0 var(--s3); } .sr-limits li { margin: 0 0 var(--s2); }
.sr-limits p { margin: 0 0 var(--s2); } .sr-limits .src { font-size: var(--t-small); color: var(--muted); overflow-wrap: anywhere; }
.sr-table { border-collapse: collapse; width: 100%; font-size: var(--t-small); }
.sr-table th, .sr-table td { text-align: left; vertical-align: top; padding: .35rem .5rem; border-bottom: 1px solid var(--rule); overflow-wrap: anywhere; }
.sr-table td.bad { color: var(--red); font-weight: 600; } .sr-scroll { overflow-x: auto; }
.sr-checks { padding-left: 1.4rem; max-width: 46rem; } .sr-checks li::marker { color: var(--accent); font-weight: 600; }
.sr-foot { padding-top: var(--s6); padding-bottom: var(--s6); font-size: var(--t-small); color: var(--muted); }
@media (min-width: 56rem) { .sr-list.two { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } }
@media print {
  .sr-banner { position: fixed; top: 0; left: 0; right: 0; background: #fff; color: #000; border: 1px solid #000; }
  body { padding-top: 2.5rem; } .sr-card, .sr-draft { break-inside: avoid; }
}
"""


def stylesheet() -> str:
    """public.css with each font URL replaced by the font itself as data, so the file opens anywhere with nothing fetched."""
    css = CSS.read_text(encoding="utf-8")

    def inline(m):
        f = FONTS / m.group(1).rsplit("/", 1)[-1]
        return 'url("data:font/woff2;base64,' + base64.b64encode(f.read_bytes()).decode("ascii") + '")'

    css = re.sub(r'url\("(/review/static/fonts/[^"]+)"\)', inline, css)
    if re.search(r"url\((?!\"data:)", css):
        raise RuntimeError("the report stylesheet would fetch something")
    return css + REPORT_CSS


def chip(text: str, tone: str) -> str:
    return f'<span class="chip {tone}">{e(text)}</span>'


def _value(c) -> str:
    if c.value_date:
        return long_date(c.value_date)
    if c.value_amount is not None:
        return f"{c.currency or ''} {c.value_amount}".strip()
    return c.value_text or c.original_text or ""


def classify(files, checklist) -> list[dict]:
    """Each file's outcome, from the intake verdict and the engine's own candidates and problems."""
    by_doc: dict[str, list[tuple[dict, list]]] = {}
    for it in checklist["items"]:
        for c in it.get("candidates", []):
            by_doc.setdefault(c["document"], []).append((it, c["problems"]))
        for ev in it.get("evidence", []):
            by_doc.setdefault(ev["document"], []).append((it, []))
    out = []
    for f in files:
        row = {"file": f, "group": None, "lines": [], "items": []}
        if not f.accepted:
            row["group"], row["lines"] = "unsupported", [REASONS.get(f.reason or "", "The file was not accepted by the intake checks.")]
            if f.reason == "archive_refused" and f.filename.lower().endswith(OFFICE_ZIP):  # a modern Office file is a ZIP inside
                row["lines"].append(
                    "Word, Excel and PowerPoint files are ZIP archives inside, so the intake checks refuse them as archives and never open "
                    "them. Save a document as PDF, or a spreadsheet as CSV, and send that."
                )
        elif f.duplicate_of:
            other = next(x.filename for x in files if x.id == f.duplicate_of)
            row["group"], row["lines"] = "duplicate", [f"The same file as {other}. It is counted once."]
        elif f.verified is None:
            row["group"], row["lines"] = (
                "unread",
                [
                    "It has no text the sample run can read (a picture or a scanned page). A person reads it."
                    if f.pages is None
                    else "No reading came back for it. A person reads it."
                ],
            )
        else:
            if f.pages is None:  # read from a picture or a scan: nothing read can be checked against the document's text
                row["lines"].append("Read from a picture or a scan. Nothing read from it can be checked against the document's own text, so a person reads it.")
            hits = by_doc.get(f.id, [])
            for it, probs in hits:
                row["items"].append(it["label"])
                if not probs or probs == ["awaiting_review"]:
                    row["group"] = row["group"] or "matched"
                    row["lines"].append(f"Matches “{it['label']}”: it passed every automatic check. A person accepts it; nothing is accepted automatically.")
                elif "outside_period" in probs:
                    row["group"] = "wrong_period" if row["group"] in (None, "matched") else row["group"]
                    row["lines"].append(f"For “{it['label']}” it is dated outside {checklist['period']['text']}, so it does not count.")
                else:
                    row["group"] = "person"
                    row["lines"].append(f"For “{it['label']}”: " + "; ".join(PROBLEM_TEXT.get(p, p.replace("_", " ")) for p in probs) + ".")
            if not hits:
                if f.verified.doc_type == "other":
                    row["group"], row["lines"] = (
                        "person",
                        ["It was read as “other”: not a business record, or a kind the reader does not name. A person reads it."],
                    )
                else:
                    row["group"], row["lines"] = (
                        "unused",
                        [
                            f"It reads as a {TYPE_TEXT.get(f.verified.doc_type, f.verified.doc_type.replace('_', ' '))}, which no item on this checklist asks for."
                        ],
                    )
        out.append(row)
    return out


def person_checks(rows, checklist, draft, defn) -> list[str]:
    out = []
    for r in rows:
        f = r["file"]
        if r["group"] == "matched":
            out.append(f"Open {f.filename} and accept it for “{r['items'][0]}” if it is right, or reject it.")
        elif r["group"] == "wrong_period":
            out.append(f"Confirm that {f.filename} is from the wrong period, and ask the client for the right one if it is needed.")
        elif r["group"] == "person":
            out.append(f"Read {f.filename} yourself. " + " ".join(r["lines"]))
        elif r["group"] == "unread":
            out.append(f"Read {f.filename} yourself: the sample run could not read its text.")
        elif r["group"] == "unsupported":
            out.append(f"{f.filename} was not read. Ask for it as a PDF or CSV if it matters.")
    for q in checklist["questions"]:
        out.append(f"Answer the checklist's question: {q['question']}")
    for it in checklist["items"]:
        if it["kind"] == "collection" and it["state"] != "not_applicable" and (it["candidates"] or it["evidence"]):
            out.append(f"Confirm whether the set of “{it['label'].lower()}” is complete. The tool cannot tell whether every one was sent.")
    if draft:
        out.append("Read the chase draft in full and change it if needed. It is never sent by this kit; a person sends any chase from their own mailbox.")
    if not checklist["template"]["practitioner_reviewed"]:
        out.append(f"Check that the checklist “{checklist['template']['title']}” suits this client. It has not been reviewed by a practitioner yet.")
    out.append(checklist["limits"])
    return out


def build(result: dict, top_html: str = "", notes: dict | None = None, title: str = "Sample run") -> str:
    """top_html: a section placed straight after the header (the firm demonstration puts its measured limits there, before any result).
    notes: file id -> lines shown first on that document's card (escaped here)."""
    defn, files, cl, draft, today = result["definition"], result["files"], result["checklist"], result["draft"], result["today"]
    notes = notes or {}
    n = e(product.NAME)
    rows = classify(files, cl)
    items = "".join(
        f'<li class="sr-card" data-item="{e(it["key"])}" data-state="{e(it["state"])}"><h3>{e(it["label"])} {chip(*STATE[it["state"]])}</h3>'
        f"<p>{e(it['explanation'])}</p></li>"
        for it in cl["items"]
    )

    def doc_card(r):
        f = r["file"]
        fields = ""
        if f.verified:
            dl = "".join(
                f"<dt>{FIELD_TEXT[c.name]}</dt><dd>{e(_value(c))}{'' if c.status == 'verified' else ' ' + chip('not checked', 'amber')}</dd>"
                for c in f.verified.candidates
                if c.status != "absent"
            )
            kind = f"<dt>Kind</dt><dd>{e(TYPE_TEXT.get(f.verified.doc_type, f.verified.doc_type.replace('_', ' ')))}</dd>"
            fields = f'<dl class="sr-fields">{kind}{dl}</dl>'
        g = {k: (t, tone) for k, t, tone in GROUPS}[r["group"]]
        return (
            f'<li class="sr-card" data-file="{e(f.filename)}" data-group="{r["group"]}"><h3>{e(f.filename)} {chip(*g)}</h3>'
            + "".join(f'<p class="sr-flag" data-note>{e(x)}</p>' for x in notes.get(f.id, ()))
            + "".join(f"<p>{e(x)}</p>" for x in r["lines"])
            + fields
            + "</li>"
        )

    docs = "".join(doc_card(r) for k, _, _ in GROUPS for r in rows if r["group"] == k)
    counts = {k: sum(r["group"] == k for r in rows) for k, _, _ in GROUPS}
    summary = " · ".join(f"{counts[k]} {t.lower()}" for k, t, _ in GROUPS if counts[k])
    missing = [it for it in cl["items"] if it["state"] == "missing"]
    miss = (
        "".join(f'<li class="sr-card" data-missing="{e(it["key"])}"><h3>{e(it["label"])}</h3><p>Asked for: {e(it["request"])}.</p></li>' for it in missing)
        or '<li class="sr-card"><p>Nothing is missing outright. Items that need a person are listed above.</p></li>'
    )
    if draft:
        draft_html = (
            f'<div class="sr-draft" data-draft><p class="sr-draft-mark">DRAFT · NOT SENT</p>'
            f"<dl><dt>To</dt><dd>{e(draft['recipient'])} (made up)</dd><dt>Subject</dt><dd>{e(draft['subject'])}</dd></dl>"
            f"<pre>{e(draft['body'])}</pre>"
            f'<p class="sr-note"><strong>DRAFT for a person at the firm to review.</strong> It is built only from the missing items above, never from '
            f"document text. This kit cannot send email; nothing has been sent.</p></div>"
        )
    else:
        draft_html = '<p class="sr-note" data-draft><strong>No DRAFT.</strong> Nothing is missing outright, so there is nothing to chase yet.</p>'
    checks = "".join(f"<li>{e(x)}</li>" for x in person_checks(rows, cl, draft, defn))
    banner = f'<p class="demo-banner sr-banner" role="note" data-banner>{e(BANNER)}</p>'
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex, nofollow">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:">
<title>{e(title)}: {e(cl["template"]["title"])} · {n}</title>
<style>{stylesheet()}</style>
</head>
<body>
{banner}
<main id="main">
<header class="wrap sr-head">
<p class="eyebrow">{brand.symbol_svg("brand-mark")} {n} · {e(title)}</p>
<h1>{e(cl["template"]["title"])}</h1>
<p class="lede">What the checklist found in {len(files)} example document{"s" if len(files) != 1 else ""} for {e(defn.client)} (made up), for {e(cl["period"]["text"])}. A person decides everything here.</p>
<dl class="sr-meta"><dt>Period</dt><dd>{e(cl["period"]["text"])}</dd><dt>Checklist</dt><dd>{e(defn.source)} · {e(cl["template"]["sha256"][:12])}</dd>
<dt>Documents</dt><dd>{e(summary)}</dd><dt>Run on</dt><dd>{e(long_date(today))}</dd></dl>
</header>
{top_html}<section class="wrap sr-section" aria-labelledby="h-checklist"><h2 id="h-checklist">The checklist for the period</h2>
<ul class="sr-list" role="list">{items}</ul></section>
<section class="wrap sr-section" aria-labelledby="h-docs"><h2 id="h-docs">The documents</h2>
<p class="sr-note">Values marked “not checked” could not be confirmed against the document's own words. Only the documents' kind, dates, names and totals are read.</p>
<ul class="sr-list two" role="list">{docs}</ul></section>
<section class="wrap sr-section" aria-labelledby="h-missing"><h2 id="h-missing">Missing</h2>
<ul class="sr-list" role="list">{miss}</ul></section>
<section class="wrap sr-section" aria-labelledby="h-draft"><h2 id="h-draft">Chase email DRAFT, for a person to review</h2>
{draft_html}</section>
<section class="wrap sr-section" aria-labelledby="h-checks"><h2 id="h-checks">What a person must check</h2>
<ol class="sr-checks">{checks}</ol></section>
</main>
<footer class="wrap sr-foot"><p>Made by the {n} sample run on {e(long_date(today))}, with the product's own intake checks, verifier and checklist engine (engine {e(ENGINE_VERSION)}). Open this file on your own computer; it loads nothing from the internet.</p></footer>
{banner}
</body>
</html>
"""
