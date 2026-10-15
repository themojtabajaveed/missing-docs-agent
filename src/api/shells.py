"""The staff screens' page shells (/staff, /review) carry {{product}} and {{monogram}} slots on disk, never the product's name itself. fill() puts
in product.NAME and its monogram (product.mark()), HTML-escaped, when a router starts, so a rename stays the one line in src/product.py. An
unknown slot, or a stray "{{", is an error at start-up, never a page that shows braces to a person. See tests/test_staff_name.py."""
import html, re
import product

SLOT = re.compile(rb"\{\{\s*([A-Za-z_]+)\s*\}\}")


def fill(page: bytes) -> bytes:
    values = {"product": product.NAME, "monogram": product.mark()}

    def one(m: re.Match) -> bytes:
        key = m.group(1).decode()
        if key not in values: raise ValueError(f"unknown slot {{{{{key}}}}} in a page shell; the slots are {sorted(values)}")
        return html.escape(values[key], quote=True).encode()
    out = SLOT.sub(one, page)
    if b"{{" in out or b"}}" in out: raise ValueError("a page shell has a malformed {{...}} slot")
    return out
