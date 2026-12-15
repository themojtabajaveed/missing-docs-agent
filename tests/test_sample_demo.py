"""The hands-on sample demo's rules over HTTP, without a database (docsdue/sample-only-hands-on). Part of: make test-public.

Proves: the demo's banner is exactly the agreed sentence and nothing else; the upload control is a plain button that accepts no file and gives
exactly the agreed answer, and the site refuses an uploaded file on every path; every route of the staff API is blocked on the public site
(any write is refused before it is read, and a read answers only the recorded sample data); and the site has no email transport."""

import json
import pathlib
import re
import uuid

import pytest
from fastapi.testclient import TestClient

from public import app as P
from public import pages
from public.settings import Settings

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = json.loads((ROOT / "src/public/demo_snapshot/index.json").read_text())
T = SNAP["tenant_id"]
OTHER = "00000000-0000-4000-8000-0000000000aa"


class Store:
    def __init__(self):
        self.rows = []

    def __call__(self, *a, **k):
        self.rows.append(a)
        return "00000000-0000-4000-8000-000000000001"


def site():
    st = Store()
    app = P.create_public_app(
        Settings(
            database_url="postgresql://fake.invalid/db", operator_name="Example Operator (test)", contact_email="privacy@example.test", form_secret=b"k" * 32
        ),
        store=st,
    )
    return TestClient(app, raise_server_exceptions=False), st


def test_the_banner_is_exactly_the_agreed_sentence_and_nothing_else():
    assert pages.DEMO_BANNER == "Interactive demo using sample data. Changes reset. No real documents or emails."
    c, _ = site()
    html = c.get("/demo").text
    banners = re.findall(r'<p class="demo-banner"[^>]*>(.*?)</p>', html, re.S)
    assert banners == [pages.DEMO_BANNER], banners
    assert 'role="region" aria-label="About this demo"' in html


DEMO_DRAFT_LINE = "This demo runs on a draft of the prompt that has not been signed off yet, so the answers are a demonstration and not the released product."


def test_the_demo_banner_says_the_prompt_is_a_draft_above_every_answer():
    """The draft line, word for word, in the banner block of the rendered /demo, above the review screen and so above its first answer.
    Asserted from the served HTML against the sentence written here, not from the constant: softened, moved out of the banner block or
    below the screen, it fails. The banner's own sentence is unchanged beside it."""
    c, _ = site()
    html = c.get("/demo").text
    assert html.count(DEMO_DRAFT_LINE) == 1, "the draft line is on /demo once, word for word"
    block = re.search(r'<div class="demo-banner-block" role="region" aria-label="About this demo">(.*?)</div>', html, re.S)
    assert block, "the banner block"
    assert re.findall(r"<p[^>]*>(.*?)</p>", block.group(1), re.S) == [
        "Interactive demo using sample data. Changes reset. No real documents or emails.",
        DEMO_DRAFT_LINE,
    ], "the banner block holds these two lines and nothing else"
    assert html.index(block.group(0)) < html.index('<div class="shell">'), "above the review screen, so above every answer"
    assert pages.DEMO_DRAFT == DEMO_DRAFT_LINE


def test_the_upload_control_accepts_no_file_and_says_exactly_how_to_try_your_own():
    assert pages.UPLOAD_REFUSAL == "To try it with your own files, contact us."
    c, st = site()
    html = c.get("/demo").text
    assert not re.search(r'<input[^>]*type\s*=\s*["\']?file', html, re.I) and "multipart" not in html.lower(), "no file input, no upload form"
    button = re.search(r'<button type="button" id="demo-upload"[^>]*>Upload documents</button>', html)
    assert button and f'data-refusal="{pages.UPLOAD_REFUSAL}"' in button.group(0), "a plain button carrying the agreed answer"
    js = (ROOT / "src/api/static/review/app.js").read_text()
    assert 'type: "file"' not in js and "FileReader" not in js and ".files" not in js, "the screen never reads a file"
    jid = SNAP["responses"][f"/v1/tenants/{T}/queue"]["json"]["items"][0]["id"]
    files = {"file": ("statement.pdf", b"%PDF-1.4 synthetic", "application/pdf")}
    for path in (
        "/demo",
        "/upload",
        f"/u/{uuid.uuid4()}",
        f"/v1/tenants/{T}/uploads",
        f"/v1/tenants/{T}/jobs/{jid}/uploads",
        f"/v1/tenants/{T}/jobs/{jid}/link-uploads",
    ):
        r = c.post(path, files=files)
        assert r.status_code in (403, 404, 405), (path, r.status_code)
        assert "set-cookie" not in r.headers
    assert st.rows == [], "nothing was stored"


def staff_routes() -> list[tuple[str, str]]:
    """Every (method, path) the staff API declares (src/api/app.py), read from its source: the public site must serve none of them."""
    src = (ROOT / "src/api/app.py").read_text()
    out = re.findall(r'@app\.(get|post|put|patch|delete)\(\s*"([^"]+)"', src)
    assert len(out) > 30, "the staff API's routes were found"
    return [(m.upper(), p) for m, p in out if p not in ("/healthz", "/readyz")]  # the two health checks are the site's own, not the staff API's


def fill(path: str, tenant: str) -> str:
    jid = SNAP["responses"][f"/v1/tenants/{T}/queue"]["json"]["items"][0]["id"]
    return re.sub(r"\{(\w+)(:[^}]*)?\}", lambda m: tenant if m.group(1) == "tid" else jid if m.group(1) == "jid" else str(uuid.uuid4()), path)


@pytest.mark.parametrize("method,path", staff_routes())
def test_every_staff_api_route_is_blocked_on_the_public_site(method, path):
    c, st = site()
    for tenant in (T, OTHER):
        url = fill(path, tenant)
        r = c.request(method, url, json={"reason": "synthetic", "action": "accept"} if method != "GET" else None)
        if method != "GET":
            assert r.status_code in (403, 404, 405), (method, url, r.status_code)
            if url.startswith("/v1/"):
                assert r.status_code == 403 and r.json()["error"] == "demo_read_only", (method, url)
        elif tenant == OTHER or not url.startswith("/v1/tenants/"):
            assert r.status_code == 404 or (url == "/v1/me" and r.status_code == 200), (method, url, r.status_code)
        else:
            assert r.status_code == 404 or url in SNAP["responses"], f"{url}: a read answers only what was recorded in the sample data"
    assert st.rows == []


def test_the_demo_cannot_write_anywhere_and_has_no_email_transport():
    c, st = site()
    for m in ("POST", "PUT", "PATCH", "DELETE"):
        assert c.request(m, f"/v1/tenants/{T}/queue", json={}).status_code == 403
        assert c.request(m, "/demo").status_code == 405
    src = "\n".join(p.read_text() for p in (ROOT / "src/public").rglob("*.py"))
    assert not re.search(r"smtplib|\bdispatch\b|import transport|from dispatch|sendmail|outbox|mail_provider", src), "the public site has no way to send email"
    assert st.rows == []


# ============================================================================================ the sample cases (docsdue/sample-only-hands-on)
def manifest_rows():
    import csv

    return list(csv.DictReader((ROOT / "docs/sample_demo/docsdue-fixture-test-manifest.csv").open(newline="")))


def test_every_manifest_row_is_built_from_its_fixture_or_listed_with_its_reason():
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import build_sample_demo as B
    import sample_cases as SC

    rows = manifest_rows()
    assert len(rows) == 28 and [r["id"] for r in rows] == [f"DD-{i:02d}" for i in range(1, 29)]
    built = {c["id"] for c in SNAP["cases"]}
    assert built | set(SNAP["not_built"]) == {r["id"] for r in rows} and not built & set(SNAP["not_built"]), "every row is either built or listed, never both"
    assert len(built) == 21 and sorted(SNAP["not_built"]) == ["DD-08", "DD-09", "DD-22", "DD-24", "DD-25", "DD-26", "DD-27"]
    assert all(len(why) > 40 for why in SNAP["not_built"].values()), "each row left out says why"
    assert SNAP["not_built"] == SC.NOT_BUILT
    for case in SC.cases():
        rec = SNAP["responses"][f"/v1/tenants/{T}/jobs/{next(c['job_id'] for c in SNAP['cases'] if c['id'] == case.id)}/requirements"]["json"]
        exp = case.expected()
        key = lambda r: {
            i["key"]: (i["state"], sorted(i["reasons"]), sorted(p for c in i.get("candidates") or [] for p in c.get("problems") or []), B.explanation_key(i))
            for i in r["items"]
        }
        assert key(rec) == key(exp), (
            f"{case.id}: what the demo shows is the engine's own answer for the fixture (states, reasons, each document's problems, explanation)"
        )
        assert case.template.content["period_kind"] == "vat_quarter", f"{case.id}: no tax-year or calendar-year case"


def test_the_one_known_limit_case_is_labelled_and_carries_the_scenarios_own_note():
    from requirements import safety

    limit = next(s for s in safety.scenarios() if s.name == "checked_but_wrong_value")
    labelled = [c for c in SNAP["cases"] if c["known_limit"]]
    assert [c["id"] for c in labelled] == ["DD-28"] and labelled[0]["known_limit"] == limit.known_limit and labelled[0]["group"] == "labelled known limit"
    c, _ = site()
    served = c.get("/demo/cases.json").json()
    assert served["cases"] == SNAP["cases"] and served["not_built"] == SNAP["not_built"] and "PROPOSED ONLY" in served["status"]


def test_every_recorded_step_is_a_real_api_answer_and_every_contact_cannot_receive_mail():
    for case in SNAP["cases"]:
        assert case["contact_email"].endswith(".example.test"), "a reserved domain: it cannot receive mail"
        nodes = case["tree"]["nodes"]
        assert nodes["r"]["parent"] is None and all(n["parent"] in nodes for k, n in nodes.items() if k != "r")
        for key, n in nodes.items():
            if key == "r" or "error" in n:
                continue
            assert "/queue-row" in n["keys"], (case["id"], key)
            for path in n["keys"]:
                assert f"/v1/tenants/{T}/sample/{case['job_id']}/{key}{path}" in SNAP["responses"], (case["id"], key, path)
    addresses = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", json.dumps(SNAP)))  # item keys like bank_statements@current have no dot
    assert addresses and all(a.endswith(".example.test") for a in addresses), sorted(a for a in addresses if not a.endswith(".example.test"))
    for k, v in SNAP["responses"].items():
        if k.endswith("/drafts") and "json" in v:
            for d in v["json"].get("items", []):
                assert d["recipient"].endswith(".example.test"), k


def test_the_copy_names_21_common_scenarios_and_never_claims_more():
    """The pages say what the sample is (21 cases of common document-checking scenarios, on sample data, not live) and never overclaim:
    not "everything" or "every case", never production-ready, never that the product or the demo sends email."""
    c, _ = site()
    text = " ".join(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c.get(p).text)) for p in ("/", "/trust", "/privacy", "/pilot", "/demo"))
    for must in (
        "common document-checking scenarios",
        "21 made-up cases",
        "hands-on demo on sample data",
        "nothing is saved or sent",
        "never sends email",
        "not every situation a practice meets",
        "labelled as a known limit",
    ):
        assert must in text, must
    for never in (
        r"\beverything\b",
        r"\bevery (case|scenario|document type|situation)\b(?! a practice meets)",
        r"\ball (cases|scenarios)\b",
        r"\bany document\b",
        r"(?<!not )production-ready",
        r"(?<!never )sends? (an )?emails?\b(?! from)",
        r"\blive data\b",
        r"\bcomplete coverage\b",
    ):
        hits = [m.group(0) for m in re.finditer(never, text, re.I)]
        assert not hits, (never, hits)
    trust = c.get("/trust").text
    assert all(f"<strong>{x['id']}</strong>" in trust for x in SNAP["cases"]) and "7 more scenarios from the same list are not in the sample yet" in trust
    assert "DD-08" not in trust and "Labelled known limit." in trust


# ============================================================================================ the checklist explanations in the snapshot
OLD_CLAUSE = "Not covered: 1 January 2026 to 31 March 2026"


def snapshot_items() -> list[tuple[str, dict]]:
    """Every checklist item in the snapshot, with the URL of the answer it was recorded in: each case as recorded and every hands-on node."""
    out = []
    for url, r in SNAP["responses"].items():
        if url.endswith("/requirements"):
            assert r["json"]["items"], f"{url}: a checklist with no items"
            out += [(url, i) for i in r["json"]["items"]]
    return out


def every_explained_dict(o, out):
    """Every dict anywhere in the snapshot that carries an item's key, state and explanation, found without reading any URL."""
    if isinstance(o, dict):
        if {"key", "state", "explanation"} <= o.keys():
            out.append(o)
        for v in o.values():
            every_explained_dict(v, out)
    elif isinstance(o, list):
        for v in o:
            every_explained_dict(v, out)
    return out


def test_every_items_explanation_is_the_engines_sentence_for_its_state_now(capsys):
    """Every item, not a sample: each recorded explanation equals what engine.explain() says for that item's state, gaps, reasons, evidence,
    candidates and flags as recorded. An item cannot pass by being absent: the items compared must be exactly every item-shaped object the
    snapshot holds, found by a separate walk. And every review-queue row that quotes an item's explanation quotes the same checklist's."""
    from requirements import engine

    items = snapshot_items()
    found = every_explained_dict(SNAP, [])
    assert len(items) == len(found) and {id(i) for _, i in items} == {id(x) for x in found}, (
        f"{len(found) - len(items)} item(s) in the snapshot are outside the comparison"
    )
    wrong = [(u, i["key"], i["explanation"], engine.explain(i, None)) for u, i in items if i["explanation"] != engine.explain(i, None)]
    assert not wrong, "\n".join(f"{u} {k}:\n  recorded {e!r}\n  engine   {x!r}" for u, k, e, x in wrong[:5])
    by_version = {}
    for u, i in items:
        job = re.search(r"/jobs/([^/]+)/requirements$", u).group(1)
        by_version.setdefault((job, SNAP["responses"][u]["json"]["checklist_version"]), {})[i["key"]] = i["explanation"]
    rows = [r for u, a in SNAP["responses"].items() for r in (a["json"]["items"] if u.endswith("/queue") else [a["json"]] if u.endswith("/queue-row") else [])]
    quoted = [(r, r["exception"]) for r in rows if (r.get("exception") or {}).get("explanation") and r["exception"].get("item")]
    for r, x in quoted:
        cl = by_version.get((r["id"], r["checklist_version"]))
        assert cl is not None and x["item"] in cl, f"{r['title']}: a queue row quotes an item whose checklist is not in the snapshot"
        assert x["explanation"] == cl[x["item"]], (r["title"], x["item"])
    with capsys.disabled():
        print(f"\n[explanations] {len(items)} items compared with engine.explain(), every one; {len(quoted)} queue rows quote an item")


def test_a_missing_item_with_a_statement_waiting_says_which_days_nothing_covers(capsys):
    """The ddb412a rule, as a rule: every missing item whose reasons include statements_awaiting_review names the days nothing received covers
    and what the waiting statements cover, never the bare clause. The old clause may stay elsewhere, where it is the true sentence; each such
    item is printed with its state and reasons."""
    items = snapshot_items()
    rule = [(u, i) for u, i in items if i["state"] == "missing" and "statements_awaiting_review" in i["reasons"]]
    assert rule, "the snapshot holds the case this rule is about"
    for u, i in rule:
        e = i["explanation"]
        assert "Nothing has been received for" in e and "waiting for a person to check" in e and "Not covered:" not in e, (u, i["key"], e)
    carriers = [(u, i) for u, i in items if OLD_CLAUSE in i["explanation"]]
    for u, i in carriers:
        assert not (i["state"] == "missing" and "statements_awaiting_review" in i["reasons"]), (u, i["key"])
        assert any(g == {"start": "2026-01-01", "end": "2026-03-31"} for g in i["gaps"]), f"{u} {i['key']}: the clause names a gap the item has"
    import collections

    why = collections.Counter((i["state"], tuple(sorted(i["reasons"])), bool(i["nothing_received_for"])) for _, i in carriers)
    with capsys.disabled():
        print(
            f"\n[old clause] {len(rule)} missing items with a statement waiting, all in the new wording; "
            f"{len(carriers)} items still carry {OLD_CLAUSE!r}, by state, reasons and whether nothing_received_for is set:"
        )
        for k, n in sorted(why.items()):
            print(f"  {n:4}  {k}")
