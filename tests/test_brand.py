"""The product name on the staff screens: one constant (brand.PRODUCT_NAME), and the old name ("Missing-Docs" and its "M/D" mark) nowhere a
person can see it. No database and no browser: it reads every file the staff API serves, renders the /staff and /review shells through their
real routers, and walks the string literals of every module under src/ (docstrings and comments are for developers and are skipped).
Identifiers that are not display names stay as they are (the repository, packages, the mda schema, MDA_* settings, the mda_token key).
The guards are checked against planted defects in a scratch copy (test_a_planted_defect_is_caught), so a guard that cannot fail fails."""
import ast, pathlib, re, shutil
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
import brand
from api import review_pages, staff_pages

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TEXT, BINARY = {".html", ".js", ".css", ".txt", ".svg", ".json"}, {".woff2", ".png", ".webp", ".ico"}
SHELLS = ("api/static/staff/index.html", "api/static/review/index.html")
# the old display name in any spelling a person could read (Missing-Docs, MISSING_DOCS, Missing Docs, MissingDocs), not the words "missing documents"
OLD = re.compile(r"(?i:\bmissing[-_\u2010\u2011]docs\b)|\bMissing ?Docs\b|\bMISSING ?DOCS\b")
OLD_MARK = re.compile(r"\bM/D\b")


def literals(path: pathlib.Path) -> list[tuple[int, str]]:
    """(line, text) of every string literal in a module, f-string parts included, docstrings excluded."""
    tree = ast.parse(path.read_text("utf-8"), str(path))
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str)}
    return [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def served_text_files(src: pathlib.Path) -> list[pathlib.Path]:
    """Every shell, script, stylesheet, font licence and template the staff API sends to a browser."""
    out = []
    for root in (src / "api" / "static", src / "api" / "templates"):
        for p in sorted(root.rglob("*")):
            if p.is_dir(): continue
            assert p.suffix in TEXT | BINARY, f"{p.relative_to(src)}: a served file of an unknown type; add its suffix to TEXT (checked) or BINARY"
            if p.suffix in TEXT: out.append(p)
    return out


def without_comments(text: str, suffix: str) -> str:
    """Comments blanked out, line numbers kept. HTML <!-- -->, CSS and JS /* */, JS // to the end of a line (a URL's "://" is not a comment)."""
    keep_lines = lambda m: "\n" * m.group(0).count("\n")
    if suffix == ".html": return re.sub(r"<!--.*?-->", keep_lines, text, flags=re.S)
    text = re.sub(r"/\*.*?\*/", keep_lines, text, flags=re.S)
    return re.sub(r"(?m)(^|\s)//.*$", r"\1", text) if suffix == ".js" else text


def old_name_hits(src: pathlib.Path) -> list[str]:
    """The old name or mark in a served file (comments included: a browser receives them), or in a string any module can show."""
    hits = [f"{p.relative_to(src)}:{n}: {line.strip()[:140]}" for p in served_text_files(src) for n, line in enumerate(p.read_text("utf-8").splitlines(), 1)
            if OLD.search(line) or OLD_MARK.search(line)]
    return hits + [f"{p.relative_to(src)}:{n}: {s[:140]!r}" for p in sorted(src.rglob("*.py")) for n, s in literals(p) if OLD.search(s)]


def spelled_out_hits(src: pathlib.Path, name: str = brand.PRODUCT_NAME) -> list[str]:
    """The staff screens' own code (src/api, src/dashboard) with the name written out instead of read from brand. Comments and docstrings may
    name the product; a copy in code would survive a rename."""
    hits = []
    for root in (src / "api", src / "dashboard"):
        for p in sorted(root.rglob("*")):
            if p.suffix == ".py": hits += [f"{p.relative_to(src)}:{n}: {s[:140]!r}" for n, s in literals(p) if name in s]
            elif p.suffix in (".html", ".js", ".css"):
                hits += [f"{p.relative_to(src)}:{n}: {line.strip()[:140]}" for n, line in enumerate(without_comments(p.read_text("utf-8"), p.suffix).splitlines(), 1)
                         if name in line]
    return hits


def slot_errors(src: pathlib.Path) -> list[str]:
    """A shell that would not start: an unknown or broken slot, or no {{product}} in its title."""
    out = []
    for rel in SHELLS:
        page = (src / rel).read_bytes()
        if b"<title>{{product}}: " not in page: out.append(f"{rel}: the title does not take the name from the {{{{product}}}} slot")
        try: brand.fill_html(page)
        except ValueError as ex: out.append(f"{rel}: {ex}")
    return out


def render(*paths: str) -> list[str]:
    app = FastAPI()
    app.include_router(staff_pages.make_router()); app.include_router(review_pages.make_router())
    with TestClient(app) as c:
        out = []
        for p in paths:
            r = c.get(p); assert r.status_code == 200, p; out.append(r.text)
        return out


def test_the_name_is_one_constant():
    assert brand.PRODUCT_NAME == "DocsDue", "the confirmed product name (a deliberate rename changes brand.py and this line)"
    assert brand.monogram(brand.PRODUCT_NAME) == "DD"


def test_nothing_a_person_sees_carries_the_old_name():
    assert {"index.html", "app.js", "app.css", "upload.html"} <= {p.name for p in served_text_files(SRC)}, "the walk found the shells, scripts, styles and templates"
    hits = old_name_hits(SRC)
    assert not hits, "the old name is still in something a person can see (use brand.PRODUCT_NAME):\n" + "\n".join(hits)


def test_the_staff_screens_never_spell_out_the_name():
    hits = spelled_out_hits(SRC)
    assert not hits, "the product name is spelled out on a staff screen; read it from brand.PRODUCT_NAME (or a {{product}} slot):\n" + "\n".join(hits)


def test_the_shells_on_disk_carry_slots_not_the_name():
    assert not slot_errors(SRC)
    for rel in SHELLS: assert brand.PRODUCT_NAME not in (SRC / rel).read_text("utf-8"), rel


def test_the_served_shells_show_the_name_and_never_the_old_one():
    name, mark = brand.PRODUCT_NAME, brand.monogram(brand.PRODUCT_NAME)
    staff, review, *assets = render("/staff", "/review", "/staff/static/app.js", "/staff/static/app.css", "/review/static/app.js", "/review/static/app.css")
    assert f"<title>{name}: staff</title>" in staff and f'<p class="brand">{name} <span class="tag">SYNTHETIC DATA</span></p>' in staff
    assert f"<title>{name}: review</title>" in review and f'<p class="mark" aria-label="{name}">{mark}</p>' in review
    for page in (staff, review, *assets):
        assert "{{" not in page and not OLD.search(page) and not OLD_MARK.search(page)


def test_a_rename_is_one_constant(monkeypatch):
    monkeypatch.setattr(brand, "PRODUCT_NAME", 'Ink & "Quill" <b>')        # also proves the name is escaped wherever it lands
    staff, review = render("/staff", "/review")
    for page in (staff, review):
        assert "Ink &amp; &quot;Quill&quot; &lt;b&gt;" in page and "<b>" not in page and "DocsDue" not in page
    assert '<title>Ink &amp; &quot;Quill&quot; &lt;b&gt;: review</title>' in review and ">IQ</p>" in review


@pytest.mark.parametrize("page", [b"<title>{{prodcut}}</title>", b"<title>{{product}</title>", b"<p>{{ }}</p>", b"<p>}}</p>"])
def test_a_broken_slot_fails_when_the_router_starts(page):
    with pytest.raises(ValueError): brand.fill_html(page)


# ---- planted defects: each one must be caught by the guard named beside it, and each harmless look-alike must pass all three
PLANTED = [  # (what, file under src/, old, new, guard that must catch it, or None for a look-alike that must pass)
    ("the old title back on /staff", "api/static/staff/index.html", "<title>{{product}}: staff</title>", "<title>Missing-Docs: staff</title>", old_name_hits),
    ("the old M/D mark back on /review", "api/static/review/index.html", "{{monogram}}</p>", "M/D</p>", old_name_hits),
    ("the old API title", "api/app.py", 'title=PRODUCT_NAME + " API"', 'title="Missing-Docs API"', old_name_hits),
    ("the old name in a staff script string", "api/static/staff/app.js", '"use strict";', '"use strict"; const X = "Missing Docs";', old_name_hits),
    ("the old name in a served comment", "api/static/review/app.css", "/* The accountant review screen", "/* Missing-Docs review screen", old_name_hits),
    ("the old name in a client upload template", "api/templates/base.html", "</head>", "<!-- missing_docs --></head>", old_name_hits),
    ("the old name on the Streamlit board", "dashboard/app.py", "st.title(PRODUCT_NAME)", 'st.title("Missing-Docs Agent")', old_name_hits),
    ("the name hard-coded on the Streamlit board", "dashboard/app.py", "st.title(PRODUCT_NAME)", 'st.title("DocsDue")', spelled_out_hits),
    ("the name hard-coded in a staff script string", "api/static/staff/app.js", '"use strict";', '"use strict"; const Y = "DocsDue";', spelled_out_hits),
    ("the name hard-coded in a shell", "api/static/staff/index.html", "<title>{{product}}: staff</title>", "<title>DocsDue: staff</title>", slot_errors),
    ("an unknown slot in a shell", "api/static/review/index.html", "{{monogram}}</p>", "{{monogramm}}</p>", slot_errors),
    ("harmless: 'missing documents' in prose", "api/static/staff/app.js", '"use strict";', '"use strict"; const Z = "Chase the missing documents";', None),
    ("harmless: the name in a script comment", "api/static/review/app.js", '"use strict";', '"use strict";\n  // the public DocsDue demo serves this screen', None),
    ("harmless: the name in a docstring", "api/staff_pages.py", '"""The staff screen (M6)', '"""The DocsDue staff screen (M6)', None),
]


@pytest.mark.parametrize("what,rel,old,new,guard", PLANTED, ids=[p[0] for p in PLANTED])
def test_a_planted_defect_is_caught(tmp_path, what, rel, old, new, guard):
    src = tmp_path / "src"
    shutil.copytree(SRC, src, ignore=shutil.ignore_patterns("__pycache__"))
    for g in (old_name_hits, spelled_out_hits, slot_errors): assert not g(src), f"the unplanted copy already fails {g.__name__}"
    p = src / rel; text = p.read_text("utf-8")
    assert text.count(old) == 1, f"the plant site moved: {old!r} in {rel}"
    p.write_text(text.replace(old, new))
    if guard is None:
        for g in (old_name_hits, spelled_out_hits, slot_errors): assert not g(src), f"{what}: a harmless look-alike is flagged by {g.__name__}"
    else: assert guard(src), f"{what}: NOT caught by {guard.__name__}"


def test_the_comment_filter_keeps_code():
    js = 'const a = "https://mail.google.com/x"; // DocsDue note\n  // DocsDue line\n/* DocsDue\nblock */ const b = "DocsDue";\n'
    out = without_comments(js, ".js")
    assert out.count("DocsDue") == 1 and 'const b = "DocsDue"' in out and "https://mail.google.com/x" in out and out.count("\n") == js.count("\n")
