"""CSV export with spreadsheet formula-injection neutralisation, and safe filename/content-type handling for stored files."""
import csv, io, re, unicodedata
from urllib.parse import quote

_TRIGGERS = ("=", "+", "-", "@", "\t", "\r", "\n")
MAX_EXPORT_ROWS = 50_000          # an export larger than this is refused (413), never silently truncated


def safe_cell(v) -> str:
    """A cell whose first meaningful character is = + - @ (or a tab/CR/LF) is prefixed with an apostrophe so spreadsheets read it as text. That covers
    formulas and DDE-style payloads such as `=cmd|' /C calc'!A0` and `@SUM(...)`.
    'First meaningful' skips every leading space-like or invisible character (space, NBSP U+00A0, BOM/ZWNBSP U+FEFF, zero-width and bidi marks, other
    control characters) because some spreadsheet apps drop them before deciding whether a cell is a formula, and it looks through compatibility forms
    (full-width '＝' is '=' after NFKC)."""
    if v is None: return ""
    s = str(v).replace("\x00", "")
    probe = unicodedata.normalize("NFKC", s)
    i = 0
    while i < len(probe) and (probe[i].isspace() or unicodedata.category(probe[i]) in ("Cc", "Cf", "Zs", "Zl", "Zp")) and probe[i] not in _TRIGGERS: i += 1
    if probe[i:i + 1] in _TRIGGERS or s[:1] in _TRIGGERS: return "'" + s
    return s


def to_csv(header: list[str], rows) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    w.writerow([safe_cell(h) for h in header])
    for r in rows: w.writerow([safe_cell(c) for c in r])
    return buf.getvalue().encode("utf-8")


def clean_filename(name: str) -> str | None:
    """Basename only; control, invisible-formatting and bidi characters removed; max 255. None if nothing usable remains."""
    name = re.split(r"[\\/]", name)[-1]
    name = "".join(c for c in name if unicodedata.category(c) not in ("Cc", "Cf", "Zl", "Zp")).strip().strip(".")
    if not name or name in (".", ".."): return None
    return name[:255]


_CT = re.compile(r"^[a-z0-9][a-z0-9!#$&^_.+-]*/[a-z0-9][a-z0-9!#$&^_.+-]*$")


def clean_content_type(h: str | None) -> str:
    """The client's Content-Type is recorded as metadata only (it is never trusted or used to serve the file)."""
    t = (h or "").split(";")[0].strip().lower()
    return t if _CT.match(t) and len(t) <= 127 else "application/octet-stream"


def attachment_header(filename: str) -> str:
    ascii_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename.encode("ascii", "ignore").decode() or "download")[:100]
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename, safe='')}"
