"""The hands-on sample demo's rules over HTTP, without a database (docsdue/sample-only-hands-on). Part of: make test-public.

Proves: the demo's banner is exactly the agreed sentence and nothing else; the upload control is a plain button that accepts no file and gives
exactly the agreed answer, and the site refuses an uploaded file on every path; every route of the staff API is blocked on the public site
(any write is refused before it is read, and a read answers only the recorded sample data); and the site has no email transport."""
import json, pathlib, re, uuid
import pytest
from fastapi.testclient import TestClient
from public import app as P, pages
from public.settings import Settings

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = json.loads((ROOT / "src/public/demo_snapshot/index.json").read_text())
T = SNAP["tenant_id"]
OTHER = "00000000-0000-4000-8000-0000000000aa"


class Store:
    def __init__(self): self.rows = []
    def __call__(self, *a, **k): self.rows.append(a); return "00000000-0000-4000-8000-000000000001"


def site():
    st = Store()
    app = P.create_public_app(Settings(database_url="postgresql://fake.invalid/db", operator_name="Example Operator (test)",
                                       contact_email="privacy@example.test", form_secret=b"k" * 32), store=st)
    return TestClient(app, raise_server_exceptions=False), st


def test_the_banner_is_exactly_the_agreed_sentence_and_nothing_else():
    assert pages.DEMO_BANNER == "Interactive demo using sample data. Changes reset. No real documents or emails."
    c, _ = site()
    html = c.get("/demo").text
    banners = re.findall(r'<p class="demo-banner"[^>]*>(.*?)</p>', html, re.S)
    assert banners == [pages.DEMO_BANNER], banners
    assert 'role="region" aria-label="About this demo"' in html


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
    for path in ("/demo", "/upload", f"/u/{uuid.uuid4()}", f"/v1/tenants/{T}/uploads", f"/v1/tenants/{T}/jobs/{jid}/uploads", f"/v1/tenants/{T}/jobs/{jid}/link-uploads"):
        r = c.post(path, files=files)
        assert r.status_code in (403, 404, 405), (path, r.status_code)
        assert "set-cookie" not in r.headers
    assert st.rows == [], "nothing was stored"


def staff_routes() -> list[tuple[str, str]]:
    """Every (method, path) the staff API declares (src/api/app.py), read from its source: the public site must serve none of them."""
    src = (ROOT / "src/api/app.py").read_text()
    out = re.findall(r'@app\.(get|post|put|patch|delete)\(\s*"([^"]+)"', src)
    assert len(out) > 30, "the staff API's routes were found"
    return [(m.upper(), p) for m, p in out if p not in ("/healthz", "/readyz")]     # the two health checks are the site's own, not the staff API's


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
            if url.startswith("/v1/"): assert r.status_code == 403 and r.json()["error"] == "demo_read_only", (method, url)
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
