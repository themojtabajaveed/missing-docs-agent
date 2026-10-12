"""Spreadsheet formula-injection neutralisation, shared by the CSV export (src/api/export.py) and CSV intake (src/intake/formats.py)."""
import unicodedata

_TRIGGERS = ("=", "+", "-", "@", "\t", "\r", "\n")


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
