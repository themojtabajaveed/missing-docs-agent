"""The sample run: a checklist definition and a folder of example documents in, one checklist result and (when anything is missing) one chase
draft out. Every step that decides anything is the product's own, unchanged:
  intake.sandbox.inspect      the intake checks (file type, size, active content, archives, Office files), in the sandbox
  intake.sandbox.text_layer   the document's own text, read in the sandbox
  sample_run.guard            refuses the whole run if a name or text looks like a real bank identifier
  sample_run.reader           proposes values, in the product's reply shape (not a model)
  extraction.schema.parse, extraction.verify.check    decide which values are verified against the document's words
  requirements.engine.evaluate                        the checklist: complete, missing or needs a person, with reasons
  drafts.compose.compose                              the chase draft, from the missing items only
The practice policy is the product's default: a person accepts every document; nothing is accepted automatically."""

import dataclasses
import datetime as dt
import hashlib
import json
import pathlib
import re
from decimal import Decimal

import yaml

from drafts import compose as C
from extraction import schema, verify
from intake import sandbox
from intake.formats import REASONS
from requirements import engine as E
from requirements import template as T
from requirements.periods import Range

from . import guard, reader

SAFE_DOMAIN = re.compile(r"@[a-z0-9.-]+\.(example|test|invalid)$|@example\.(com|org|net)$", re.I)  # reserved names: no real mailbox
DEFINITION_KEYS = {"template", "client", "client_aliases", "period", "facts", "practice", "recipient"}
MAX_FILES = 20


class Refused(Exception):
    """The run is refused before any report is written; each line says why."""

    def __init__(self, lines: list[str]):
        super().__init__("\n".join(lines))
        self.lines = lines


@dataclasses.dataclass
class Definition:
    template: T.Template
    client: str
    aliases: tuple
    period: Range
    facts: dict
    practice: str
    recipient: str
    source: str


@dataclasses.dataclass
class FileResult:
    id: str
    filename: str
    sha256: str
    accepted: bool  # passed the intake checks
    reason: str | None = None  # the intake refusal reason code
    kind: str | None = None  # pdf | csv | png | jpeg
    pages: list | None = None  # the text layer; None for a picture or a scan
    reply: dict | None = None  # what the reader proposed
    parsed: schema.Reply | None = None  # the same, after the product's strict parse
    verified: verify.Verified | None = None
    duplicate_of: str | None = None
    document: E.Document | None = None
    mime: str | None = None  # the intake's type for the released copy
    n_pages: int | None = None
    released: bytes | None = dataclasses.field(default=None, repr=False)  # the released copy: what a picture or a scan is read from


def load_definition(path: pathlib.Path) -> Definition:
    try:
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        raise Refused([f"{path.name}: the checklist definition could not be read ({type(e).__name__})."]) from None
    if not isinstance(d, dict):
        raise Refused([f"{path.name}: the checklist definition is not a mapping of keys to values."])
    probs = [f"{path.name}: unknown key {k!r}." for k in sorted(set(d) - DEFINITION_KEYS)]
    for k in ("template", "client", "period"):
        if k not in d:
            probs.append(f"{path.name}: {k!r} is required.")
    if probs:
        raise Refused(probs)
    t = d["template"]
    try:
        if isinstance(t, str) and t in T.builtins():
            tpl, src = T.builtins()[t], f"built-in template {t}"
        else:
            p = (path.parent / str(t)).resolve()
            tpl, src = T.load_yaml(p.read_text(encoding="utf-8")), f"template file {p.name}"
    except T.TemplateError as e:
        raise Refused([f"{path.name}: the template is not valid: {'; '.join(e.args[0][:5])}"]) from None
    except OSError:
        raise Refused([f"{path.name}: template {t!r} is neither a built-in template ({', '.join(T.builtins())}) nor a readable file."]) from None
    try:
        per = d["period"]
        start, end = (v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v)) for v in (per["start"], per["end"]))
    except (TypeError, KeyError, ValueError):
        raise Refused([f"{path.name}: period needs start and end dates written as YYYY-MM-DD."]) from None
    if end < start:
        raise Refused([f"{path.name}: the period ends before it starts."])
    recipient = str(d.get("recipient") or "client@example.test")
    if not SAFE_DOMAIN.search(recipient):
        raise Refused([f"{path.name}: recipient must be a made-up address on a reserved domain (for example name@client.example.test), never a real one."])
    facts = d.get("facts") or {}
    if not isinstance(facts, dict):
        raise Refused([f"{path.name}: facts must be a mapping of question keys to answers."])
    hits = guard.scan_text(path.name, [path.read_text(encoding="utf-8")])
    if hits:
        raise Refused([h.text() for h in hits])
    return Definition(
        tpl,
        str(d["client"]),
        tuple(str(a) for a in d.get("client_aliases") or ()),
        Range(start, end),
        facts,
        str(d.get("practice") or "Example Practice (sample)"),
        recipient,
        src,
    )


def documents(folder: pathlib.Path) -> list[pathlib.Path]:
    if not folder.is_dir():
        raise Refused([f"{folder}: not a folder."])
    files = sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))
    if not files:
        raise Refused([f"{folder}: the folder has no documents."])
    if len(files) > MAX_FILES:
        raise Refused([f"{folder}: {len(files)} files; a sample run takes at most {MAX_FILES}. Send one workflow's worth of examples."])
    return files


def field(c: verify.Candidate) -> E.Field:
    """A verified candidate as the engine reads it: the same mapping the product stores and reloads (requirements/store.py)."""
    alts = tuple(dt.date.fromisoformat(a) for a in c.alternatives) if c.name in verify.DATE_FIELDS else ()
    return E.Field(c.status, c.value_date, alts, c.value_amount if isinstance(c.value_amount, Decimal) else None, c.currency, c.value_text)


def read_folder(defn: Definition, folder: pathlib.Path, today: dt.date, read=None, read_file=None) -> list[FileResult]:
    """read(pages, client_names) -> a reply as JSON text, or None if no valid reply came back. The default is the label reader; the
    repeatable sample demonstration (scripts/run_sample_demonstration.py) passes the product's extraction chain against the fake provider.
    read_file(file_result) -> the same, for EVERY accepted file, pictures and scans included (file_result.released is the copy to read): the
    firm demonstration (sample_run.firm_demo) passes one, replaying a recorded model reading by the file's sha256. When it is given, read is unused."""
    read = read or reader.read
    out, hits = [], []
    seen: dict[str, str] = {}
    names = (defn.client, *defn.aliases)
    for i, p in enumerate(documents(folder), start=1):
        data = p.read_bytes()
        r = FileResult(f"doc-{i:02d}", p.name, hashlib.sha256(data).hexdigest(), False)
        hits += guard.scan_name(p.name)
        verdict, released = sandbox.inspect(data)
        r.accepted, r.reason, r.kind, r.mime, r.n_pages, r.released = verdict.ok, verdict.reason, verdict.kind, verdict.mime, verdict.pages, released
        if verdict.ok and released is not None:  # an accepted file always has a released copy
            _, r.pages = sandbox.text_layer(released)
            if r.pages is not None:
                hits += guard.scan_text(p.name, r.pages)
        out.append(r)
        if r.sha256 in seen:
            r.duplicate_of = seen[r.sha256]
        else:
            seen[r.sha256] = r.id
    if hits:
        raise Refused([h.text() for h in hits])
    for r in out:
        if not r.accepted:
            r.document = E.Document(r.id, r.filename, "rejected")
            continue
        if r.duplicate_of:
            r.document = E.Document(r.id, r.filename, "duplicate", duplicate_of=r.duplicate_of)
            continue
        if read_file is None and r.pages is None:  # a picture or a scan: the label reader cannot read one, so a person reads it
            r.document = E.Document(r.id, r.filename, "clean", "failed_recoverable")
            continue
        raw = read_file(r) if read_file is not None else read(r.pages, names)
        if raw is None:
            r.document = E.Document(r.id, r.filename, "clean", "failed_recoverable")
            continue
        try:
            r.reply = json.loads(raw)
        except ValueError:
            r.reply = None
        parsed = schema.parse(raw, len(r.pages) if r.pages is not None else r.n_pages)
        if parsed.reply is None:
            r.document = E.Document(r.id, r.filename, "clean", "failed_recoverable")
            continue
        r.parsed = parsed.reply
        r.verified = verify.check(parsed.reply, r.pages, today)
        r.document = E.Document(
            r.id,
            r.filename,
            "clean",
            r.verified.state,
            r.verified.doc_type,
            {c.name: field(c) for c in r.verified.candidates if c.status != "absent"},
            r.verified.vat_number_present,
        )
    return out


def run(definition: pathlib.Path, folder: pathlib.Path, today: dt.date, read=None, read_file=None) -> dict:
    defn = load_definition(definition)
    files = read_folder(defn, folder, today, read, read_file)
    job = E.Job(defn.period, (defn.client, *defn.aliases), dict(defn.facts), tuple(f.document for f in files))
    checklist = E.evaluate(defn.template, job)
    draft = C.compose(checklist, defn.client, defn.practice, defn.recipient) if C.requested(checklist) else None
    return {"definition": defn, "files": files, "checklist": checklist, "draft": draft, "today": today, "reasons": REASONS}
