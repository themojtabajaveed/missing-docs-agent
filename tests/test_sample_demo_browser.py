"""The hands-on sample demo in Chromium at 390 px and 1280 px (docsdue/sample-only-hands-on). Part of: make test-public-ui.

Proves: the banner reads exactly the agreed sentence; "Upload documents" opens no file chooser, ignores a dropped file and answers exactly
"To try it with your own files, contact us."; Reset puts the demo back to how it started; and over a whole session the browser makes only GET
requests to this site, stores nothing about the visitor (no cookie, nothing in sessionStorage, and in localStorage only the keyboard-shortcut
switch) and never reaches another host."""
import pytest
from public import pages
from test_staff_ui_browser import browser, axe, no_sideways                    # noqa: F401 (fixtures)
from test_handoff_ui_browser import guarded
from test_upload_page_browser import WIDTHS
from test_public_ui_browser import public, SNAP                                # noqa: F401 (fixture)

ALLOWED_LOCAL = {"mda.single-key-shortcuts"}                                    # a keyboard preference (WCAG 2.1.4), never anything a visitor typed


def requests_of(ctx):
    seen = []
    ctx.on("request", lambda r: seen.append((r.method, r.url)))
    return seen


def rows(page): return page.locator("ol#rows li[data-job]").count()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_banner_reads_exactly_the_agreed_sentence(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page(); page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        assert page.locator(".demo-banner").count() == 1 and page.locator(".demo-banner").inner_text() == pages.DEMO_BANNER
        assert page.locator(".demo-banner").is_visible() and page.locator("#demo-reset").is_visible() and page.locator("#demo-upload").is_visible()
        axe(page, "sample-demo-queue", width); no_sideways(page)
        assert net["blocked"] == []
    finally: ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_upload_accepts_no_file_clicked_or_dropped_and_says_exactly_how_to_try_your_own(public, browser, width):
    base, store = public
    ctx, net = guarded(browser, width, bypass=True)
    seen = requests_of(ctx)
    try:
        page = ctx.new_page(); choosers = []
        page.on("filechooser", lambda fc: choosers.append(fc))
        page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        assert page.locator("input[type=file]").count() == 0
        page.click("#demo-upload"); page.wait_for_timeout(300)
        msg = page.locator("#demo-upload-msg")
        assert msg.inner_text() == pages.UPLOAD_REFUSAL and choosers == [], "no file chooser opens"
        assert msg.locator("a").get_attribute("href") == "/pilot" and msg.get_attribute("role") == "status"
        page.click("#demo-reset"); page.wait_for_function("document.getElementById('demo-upload-msg').textContent === ''")
        url = page.url
        page.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File(["%PDF-1.4 synthetic"], "statement.pdf", { type: "application/pdf" }));
            const t = document.getElementById('main'); for (const type of ['dragenter', 'dragover', 'drop']) t.dispatchEvent(new DragEvent(type, { dataTransfer: dt, bubbles: true, cancelable: true })); }""")
        page.wait_for_timeout(200)
        assert msg.inner_text() == pages.UPLOAD_REFUSAL and page.url == url, "a dropped file is refused the same way and never opened"
        assert all(m == "GET" for m, _ in seen) and store.rows == [] and net["blocked"] == []
    finally: ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_reset_puts_the_demo_back_to_how_it_started(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page(); page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        n, first = rows(page), page.locator("ol#rows li[data-selected='true']").get_attribute("data-job")
        page.locator("ol#rows li[data-job] label.pick").first.click()
        page.fill("#q-search", SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"][-1]["client"])
        page.wait_for_function(f"document.querySelectorAll('ol#rows li[data-job]').length < {n}")
        page.click("#demo-upload")
        page.click("#demo-reset"); page.wait_for_function(f"document.querySelectorAll('ol#rows li[data-job]').length === {n}")
        assert page.input_value("#q-search") == "" and page.locator("ol#rows input[type=checkbox]:checked").count() == 0
        assert page.locator("ol#rows li[data-selected='true']").get_attribute("data-job") == first
        assert page.locator("#demo-upload-msg").inner_text() == "" and "has been reset" in page.locator("#status").inner_text()
        assert page.evaluate("() => Object.keys(window).filter(k => /sandbox/i.test(k))") == [], "the state is the app's own, not a global"
        q = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
        page.goto(f"{base}/demo#/job/{q[0]['id']}/review"); page.wait_for_selector("section[aria-label='Finding']")
        page.click("#demo-reset"); page.wait_for_selector("ol#rows li[data-job]")
        assert page.url.endswith("#/queue") and "has been reset" in page.locator("#status").inner_text(), "Reset from any screen returns to the queue"
    finally: ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_a_whole_session_makes_no_network_write_and_stores_nothing_about_the_visitor(public, browser, width):
    base, store = public
    ctx, net = guarded(browser, width, bypass=True)
    seen = requests_of(ctx)
    try:
        page = ctx.new_page(); page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        q = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
        page.fill("#q-search", "a"); page.keyboard.press("Escape")
        page.locator("ol#rows li[data-job] label.pick").first.click()
        for r in q[:3]:
            page.goto(f"{base}/demo#/job/{r['id']}/review"); page.wait_for_selector("section[aria-label='Finding'], .problem")
            page.goto(f"{base}/demo#/job/{r['id']}/draft"); page.wait_for_timeout(300)
        page.click("#demo-upload"); page.click("#demo-reset"); page.wait_for_selector("ol#rows li[data-job]")
        writes = [(m, u) for m, u in seen if m != "GET"]
        assert writes == [], f"the demo wrote to the network: {writes}"
        assert all(u.startswith(base) for _, u in seen) and net["blocked"] == [] and net["gmail"] == [], "nothing went to another host"
        assert ctx.cookies() == [] and page.evaluate("sessionStorage.length") == 0
        assert set(page.evaluate("Object.keys(localStorage)")) <= ALLOWED_LOCAL
        assert store.rows == []
    finally: ctx.close()
