"""The product's name is one constant, src/product.py (confirmed by the founder on 14 Oct 2026). Part of: make test-public.

Proves: no page, template, title, page metadata, script, test, config or SQL file types the display name itself, so a rename is one line;
and a rename reaches every page the public site serves, its titles and metadata, and the demo's review shell, with the monogram derived
from the new name. Docs keep the name in prose (docs/milestones/UX_PLAN.md, call C-15) and artifacts/ records past runs, so neither is
scanned. Lower- and upper-case technical identifiers (the docsdue schema, the docsdue_app role, DOCSDUE_* settings) are not the display
name and stay put through a rename."""
import pathlib, re, subprocess
from fastapi.testclient import TestClient
import product
from public import app as P
from public.settings import Settings

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPELLED = re.compile(r"[ \-]?".join(re.findall(r"[A-Z][a-z0-9]*", product.NAME)))     # the name as typed, or with a space or hyphen


def test_the_name_is_typed_only_in_its_constant():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    scanned, found = 0, []
    for rel in files:
        if rel.startswith(("docs/", "artifacts/")) or rel.endswith(".md") or rel == "src/product.py": continue
        try: text = (ROOT / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError): continue                             # pictures, fonts, PDFs
        scanned += 1
        found += [f"{rel}:{n}" for n, line in enumerate(text.splitlines(), 1) if SPELLED.search(line)]
    assert scanned > 200, "the scan reached the repository's files"
    assert not found, "the product's name is typed outside src/product.py (use product.NAME): " + ", ".join(found)


def test_a_rename_is_one_line_and_reaches_every_page_title_and_the_demo_shell(monkeypatch):
    monkeypatch.setattr(product, "NAME", "Ledgerline")
    settings = Settings(database_url="postgresql://fake.invalid/db", operator_name="Example Operator (test)", contact_email="privacy@example.test", form_secret=b"k" * 32)
    c = TestClient(P.create_public_app(settings), raise_server_exceptions=False)
    for path in ("/", "/demo", "/pilot", "/pilot/thanks", "/privacy", "/no-such-page"):
        page = c.get(path).text
        assert "Ledgerline" in page and not re.search(r"Docs[ \-]?Due", page), path
    home = c.get("/").text
    assert "<title>A review queue for missing client documents · Ledgerline</title>" in home
    assert '<meta name="description" content="Ledgerline is a demo of a review queue' in home and '<a class="brand" href="/">Ledgerline <span' in home
    demo = c.get("/demo").text
    assert "<title>Ledgerline demo: review queue</title>" in demo and '<p class="mark" aria-label="Ledgerline">L</p>' in demo
    assert "<span>Ledgerline demo: nothing is saved or sent.</span>" in demo
    closed = TestClient(P.create_public_app(Settings()), raise_server_exceptions=False).get("/pilot").text
    assert '<a class="btn" href="/">About Ledgerline</a>' in closed


def test_the_monogram_is_derived_from_the_name():
    assert product.mark() == "".join(ch for ch in product.NAME if ch.isupper())[:2], "the rail shows the name's capitals"
    assert product.mark("Ledgerline") == "L" and product.mark("AbcDef Ghi") == "AD" and product.mark("ledger") == "le"
