"""The product's display name, held in this one constant. The staff screens (/staff, /review), the API title and the Streamlit board take it
from here: a page shell on disk carries {{product}} and {{monogram}} slots, never the name itself, and fill_html() puts the name in when the
router starts. tests/test_brand.py fails if the old name comes back in anything a person sees, or if a staff screen spells the name out
instead of reading it from here. A rename is a change to PRODUCT_NAME, nothing else.

Identifiers are not display names and stay as they are: the repository (missing-docs-agent), the Python packages, the database schema
(mda), the token audience, the MDA_* settings and the browser's mda_token key."""
import html, re

PRODUCT_NAME = "DocsDue"

SLOT = re.compile(rb"\{\{\s*([A-Za-z_]+)\s*\}\}")


def monogram(name: str) -> str:
    """The rail mark, set in type (there is no logo): the name's first two capitals, "DocsDue" -> "DD"."""
    return "".join(ch for ch in name if ch.isupper())[:2] or name[:2].upper()


def fill_html(page: bytes) -> bytes:
    """A page shell with every {{product}} / {{monogram}} slot replaced by the HTML-escaped name. An unknown slot, or a stray "{{", is an error
    when the router starts, never a page that shows braces to a person."""
    values = {"product": PRODUCT_NAME, "monogram": monogram(PRODUCT_NAME)}

    def one(m: re.Match) -> bytes:
        key = m.group(1).decode()
        if key not in values: raise ValueError(f"unknown slot {{{{{key}}}}} in a page shell; the slots are {sorted(values)}")
        return html.escape(values[key], quote=True).encode()
    out = SLOT.sub(one, page)
    if b"{{" in out or b"}}" in out: raise ValueError("a page shell has a malformed {{...}} slot")
    return out
