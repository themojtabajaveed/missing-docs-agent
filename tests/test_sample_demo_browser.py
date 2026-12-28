"""The hands-on sample demo in Chromium at 390 px and 1280 px (docsdue/sample-only-hands-on). Part of: make test-public-ui.

Proves: the demo's controls are visible and its queue passes axe; "Upload documents" opens no file chooser, ignores a dropped file and answers exactly
"To try it with your own files, contact us."; Reset puts the demo back to how it started; and over a whole session the browser makes only GET
requests to this site, stores nothing about the visitor (no cookie, nothing in sessionStorage, and in localStorage only the keyboard-shortcut
switch) and never reaches another host."""

import itertools
import json
import pathlib
import socket
import threading
import time

import pytest
import uvicorn
from test_handoff_ui_browser import guarded
from test_staff_ui_browser import axe, browser, no_sideways  # fixtures
from test_upload_page_browser import WIDTHS

from public import app as P
from public import pages
from public.settings import Settings

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = json.loads((ROOT / "src/public/demo_snapshot/index.json").read_text())  # the live demo: the sample cases


class Store:
    def __init__(self):
        self.rows = []

    def __call__(self, *a, **k):
        self.rows.append(a)
        return "00000000-0000-4000-8000-000000000001"


@pytest.fixture
def public():
    store, ticks = Store(), itertools.count()
    settings = Settings(
        database_url="postgresql://fake.invalid/db",
        operator_name="Example Operator (test)",
        contact_email="privacy@example.test",
        form_secret=b"b" * 32,
        pages_burst=5000,
        pages_per_minute=60000,
        per_ip_pilot_per_hour=100,
    )
    app = P.create_public_app(settings, store=store, clock=lambda: time.time() + 5 * next(ticks))
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    for _ in range(200):
        if srv.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", store
    srv.should_exit = True
    t.join(10)


ALLOWED_LOCAL = {"mda.single-key-shortcuts"}  # a keyboard preference (WCAG 2.1.4), never anything a visitor typed


def requests_of(ctx):
    seen = []
    ctx.on("request", lambda r: seen.append((r.method, r.url)))
    return seen


def rows(page):
    return page.locator("ol#rows li[data-job]").count()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_demo_controls_are_visible_and_the_queue_passes_axe(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page()
        page.goto(base + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        assert page.locator("#demo-reset").is_visible() and page.locator("#demo-upload").is_visible()
        axe(page, "sample-demo-queue", width)
        no_sideways(page)
        assert net["blocked"] == []
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_upload_accepts_no_file_clicked_or_dropped_and_says_exactly_how_to_try_your_own(public, browser, width):
    base, store = public
    ctx, net = guarded(browser, width, bypass=True)
    seen = requests_of(ctx)
    try:
        page = ctx.new_page()
        choosers = []
        page.on("filechooser", lambda fc: choosers.append(fc))
        page.goto(base + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        assert page.locator("input[type=file]").count() == 0
        page.click("#demo-upload")
        page.wait_for_timeout(300)
        msg = page.locator("#demo-upload-msg")
        assert msg.inner_text() == pages.UPLOAD_REFUSAL and choosers == [], "no file chooser opens"
        assert msg.locator("a").get_attribute("href") == "/pilot" and msg.get_attribute("role") == "status"
        page.click("#demo-reset")
        page.wait_for_function("document.getElementById('demo-upload-msg').textContent === ''")
        url = page.url
        page.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File(["%PDF-1.4 synthetic"], "statement.pdf", { type: "application/pdf" }));
            const t = document.getElementById('main'); for (const type of ['dragenter', 'dragover', 'drop']) t.dispatchEvent(new DragEvent(type, { dataTransfer: dt, bubbles: true, cancelable: true })); }""")
        page.wait_for_timeout(200)
        assert msg.inner_text() == pages.UPLOAD_REFUSAL and page.url == url, "a dropped file is refused the same way and never opened"
        assert all(m == "GET" for m, _ in seen) and store.rows == [] and net["blocked"] == []
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_reset_puts_the_demo_back_to_how_it_started(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page()
        page.goto(base + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        n, first = rows(page), page.locator("ol#rows li[data-selected='true']").get_attribute("data-job")
        page.locator("ol#rows li[data-job] label.pick").first.click()
        page.fill("#q-search", SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"][-1]["client"])
        page.wait_for_function(f"document.querySelectorAll('ol#rows li[data-job]').length < {n}")
        page.click("#demo-upload")
        page.click("#demo-reset")
        page.wait_for_function(f"document.querySelectorAll('ol#rows li[data-job]').length === {n}")
        assert page.input_value("#q-search") == "" and page.locator("ol#rows input[type=checkbox]:checked").count() == 0
        assert page.locator("ol#rows li[data-selected='true']").get_attribute("data-job") == first
        assert page.locator("#demo-upload-msg").inner_text() == "" and "has been reset" in page.locator("#status").inner_text()
        assert page.evaluate("() => Object.keys(window).filter(k => /sandbox/i.test(k))") == [], "the state is the app's own, not a global"
        q = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
        page.goto(f"{base}/demo#/job/{q[0]['id']}/review")
        page.wait_for_selector("section[aria-label='Finding']")
        page.click("#demo-reset")
        page.wait_for_selector("ol#rows li[data-job]")
        assert page.url.endswith("#/queue") and "has been reset" in page.locator("#status").inner_text(), "Reset from any screen returns to the queue"
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_a_whole_session_makes_no_network_write_and_stores_nothing_about_the_visitor(public, browser, width):
    base, store = public
    ctx, net = guarded(browser, width, bypass=True)
    seen = requests_of(ctx)
    try:
        page = ctx.new_page()
        page.goto(base + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        q = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
        page.fill("#q-search", "a")
        page.keyboard.press("Escape")
        page.locator("ol#rows li[data-job] label.pick").first.click()
        for r in q[:3]:
            page.goto(f"{base}/demo#/job/{r['id']}/review")
            page.wait_for_selector("section[aria-label='Finding'], .problem")
            page.goto(f"{base}/demo#/job/{r['id']}/draft")
            page.wait_for_timeout(300)
        page.click("#demo-upload")
        page.click("#demo-reset")
        page.wait_for_selector("ol#rows li[data-job]")
        writes = [(m, u) for m, u in seen if m != "GET"]
        assert writes == [], f"the demo wrote to the network: {writes}"
        assert all(u.startswith(base) for _, u in seen) and net["blocked"] == [] and net["gmail"] == [], "nothing went to another host"
        assert ctx.cookies() == [] and page.evaluate("sessionStorage.length") == 0
        assert set(page.evaluate("Object.keys(localStorage)")) <= ALLOWED_LOCAL
        assert store.rows == []
    finally:
        ctx.close()


CASES = {c["id"]: c for c in SNAP["cases"]}


def wait_for_case_heading(page, client, what, timeout=15000):
    """The case screen renders asynchronously, so assert only once its heading is the client's.

    A plain inner_text() straight after a selector that is already on screen reads the case that was
    there before: the screen is replaced when the new one is ready, not when the link is followed."""
    try:
        page.wait_for_function(
            "(want) => { const h = document.querySelector('h1'); return !!h && h.innerText.trim() === want; }",
            arg=client, timeout=timeout)  # fmt: skip
    except Exception as e:
        got = page.locator("h1").first.inner_text() if page.locator("h1").count() else "(no heading)"
        raise AssertionError(f"{what}: heading is {got!r}, expected {client!r}") from e


T = SNAP["tenant_id"]


@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_known_limit_case_is_labelled_where_it_is_listed_and_where_it_is_read(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page()
        page.goto(base + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        limit = CASES["DD-28"]
        tagged = page.locator("ol#rows li[data-job] [data-known-limit]")
        assert (
            tagged.count() == 1 and tagged.inner_text() == "Known limit" and page.locator(f"li[data-job='{limit['job_id']}'] [data-known-limit]").count() == 1
        )
        page.goto(f"{base}/demo#/job/{limit['job_id']}/review")
        page.wait_for_selector("section.casenote")
        note = page.locator("section.casenote")
        assert "Sample case DD-28 · labelled known limit" in note.text_content() and limit["known_limit"] in note.locator("[data-known-limit]").inner_text()
        other = CASES["DD-03"]
        page.goto(f"{base}/demo#/job/{other['job_id']}/review")
        page.wait_for_selector("section.casenote[data-case='DD-03']")
        assert page.locator("[data-known-limit]").count() == 0 and "Sample case DD-03" in page.locator("section.casenote").text_content()
        # the box is written for an accountant: no source file, test name or fixture wording, on a case that names an invoice set too
        wrong = CASES["DD-06"]
        page.goto(f"{base}/demo#/job/{wrong['job_id']}/review")
        page.wait_for_selector("section.casenote[data-case='DD-06']")
        box = page.locator("section.casenote").text_content()
        assert "bank statement for the wrong period" in box and "purchase invoices" in box, box
        assert not any(w in box.lower() for w in ("src/", ".py", "fixture", wrong["source"].split(": ")[1])), box
        axe(page, "sample-case-note", width)
        no_sideways(page)
        assert net["blocked"] == []
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_a_decision_changes_this_tab_only_shows_the_recorded_answer_and_reset_puts_it_back(public, browser, width):
    base, store = public
    ctx, net = guarded(browser, width, bypass=True)
    seen = requests_of(ctx)
    try:
        case = CASES["DD-02"]
        J = case["job_id"]
        node = next(
            k for k, n in case["tree"]["nodes"].items() if n["step"] and n["step"]["op"] == "link" and n["step"]["action"] == "accept" and n["parent"] == "r"
        )
        after = SNAP["responses"][f"/v1/tenants/{T}/sample/{J}/{node}/queue-row"]["json"]
        page = ctx.new_page()
        page.goto(f"{base}/demo#/job/{J}/review")
        page.wait_for_selector("[data-verb='accept-document']")
        page.click("[data-verb='accept-document']")
        page.fill("form.form input[type=text]", "Checked in the demo")
        page.click("form.form button[type=submit]")
        page.wait_for_selector("ol#rows li[data-job]")
        assert "Document accepted" in page.locator("#status").inner_text()
        assert any(u.endswith(f"/sample/{J}/{node}/queue-row") for _, u in seen), "the queue shows what the real API answered after that step"
        row = page.locator(f"ol#rows li[data-job='{J}']")
        assert after["exception"]["chip"] in row.inner_text()
        other = ctx.browser.new_context(viewport=WIDTHS[width]).new_page()  # another visitor, at the same moment
        other.goto(f"{base}/demo#/job/{J}/review")
        other.wait_for_selector("[data-verb='accept-document']")
        assert other.locator("[data-verb='accept-document']").is_enabled(), "another visitor still sees the case as it starts"
        other.context.close()
        n = len(seen)
        page.reload()
        page.wait_for_selector("ol#rows li[data-job]")
        page.wait_for_timeout(300)
        assert not any("/sample/" in u for _, u in seen[n:]), "a reload starts again: nothing was kept"
        page.goto(f"{base}/demo#/job/{J}/review")
        page.wait_for_selector("[data-verb='accept-document']")
        page.click("[data-verb='accept-document']")
        page.fill("form.form input[type=text]", "Again")
        page.click("form.form button[type=submit]")
        page.wait_for_selector("ol#rows li[data-job]")
        n = len(seen)
        page.click("#demo-reset")
        page.wait_for_function("document.getElementById('status').textContent.includes('has been reset')")
        page.goto(f"{base}/demo#/job/{J}/review")
        page.wait_for_selector("[data-verb='accept-document']")
        page.wait_for_timeout(300)
        assert page.locator("[data-verb='accept-document']").is_enabled() and not any("/sample/" in u for _, u in seen[n:]), (
            "Reset puts the case back to how it started"
        )
        assert [m for m, _ in seen if m != "GET"] == [] and store.rows == [] and net["blocked"] == [], "no write ever left the browser"
        assert ctx.cookies() == [] and page.evaluate("sessionStorage.length") == 0 and set(page.evaluate("Object.keys(localStorage)")) <= ALLOWED_LOCAL
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_a_chase_draft_can_be_made_and_approved_in_the_tab_and_nothing_opens_a_mailbox(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)
    seen = requests_of(ctx)
    try:
        J = CASES["DD-03"]["job_id"]
        page = ctx.new_page()
        page.goto(f"{base}/demo#/job/{J}/draft")
        page.wait_for_selector("text=Make a draft from the checklist")
        page.click("text=Make a draft from the checklist")
        page.wait_for_selector("[data-verb='approve']")
        assert page.locator(".msg dd").first.inner_text().endswith(".example.test"), "a made-up address that cannot receive mail"
        assert page.locator("[data-gmail='draft']").is_disabled()
        page.click("[data-verb='approve']")
        page.wait_for_selector("h2:has-text('Approved message')")
        for b in page.locator("[data-gmail], [data-verb='handoff'], #report button").all():
            assert b.is_disabled(), "in the demo nothing opens a mailbox or records a send"
        assert "Approved (done)" in page.locator("#chain").inner_text()
        page.goto(f"{base}/demo#/job/{J}/review")
        page.wait_for_selector("[data-verb='waive']")
        page.click("[data-verb='waive']")
        page.fill("form.form input[type=text]", "One more")
        page.click("form.form button[type=submit]")
        page.wait_for_function("document.getElementById('status').textContent.includes('does not go further')")
        assert [m for m, _ in seen if m != "GET"] == [] and net["gmail"] == [] and net["blocked"] == []
        axe(page, "sample-after-approval", width)
    finally:
        ctx.close()


def test_no_deadline_is_counted_against_a_sample_case(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop", bypass=True)
    try:
        page = ctx.new_page()
        page.goto(base + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        text = page.locator("main").inner_text()
        assert "Overdue" not in text and "overdue" not in text and " due " not in text and "no due date" not in text
        assert "21 sample cases of common document-checking scenarios" in text
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_a_case_label_in_the_link_opens_that_case(public, browser, width):
    """A link may name the case (DD-06) instead of the id inside the snapshot, because the id changes on every demo build and the label does
    not. The label resolves to the case the snapshot holds today, the id still works, a label that is not a case still says so, and the label
    keeps working on the chase-draft screen a visitor reaches from the finding."""
    base, _ = public
    cases = {c["id"]: c for c in SNAP["cases"]}
    dd06, dd19 = cases["DD-06"], cases["DD-19"]
    ctx, _ = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for label, case in (("DD-06", dd06), ("dd-06", dd06), ("DD-19", dd19)):
            page.goto(f"{base}/demo#/job/{label}/review")
            page.wait_for_selector("section[aria-label='Finding']")
            wait_for_case_heading(page, case["client"], f"{label} opens its own case")
        page.goto(f"{base}/demo#/job/{dd06['job_id']}/review")  # the snapshot's own id still opens it
        page.wait_for_selector("section[aria-label='Finding']")
        wait_for_case_heading(page, dd06["client"], "the snapshot's own job id opens its case")
        page.goto(f"{base}/demo#/job/DD-06/draft")  # the label survives the move to the draft
        page.wait_for_selector("section[aria-label='Finding'], h1")
        assert "Chase draft" in page.locator("h1").first.inner_text()
        page.wait_for_selector(f"h2:has-text('{dd06['client']}')")  # and it is that case's draft
        page.goto(f"{base}/demo#/job/DD-99/review")  # a label that is not a case
        page.wait_for_selector(".problem")
        assert "Not in the demo" in page.locator(".problem").inner_text()
        assert errors == []
    finally:
        ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_every_case_opens_at_its_top_wherever_the_last_case_was_scrolled_to(public, browser, width):
    """The review screen routes by the address's #fragment, and a browser keeps the scroll position when only the fragment changes. So a
    visitor who scrolled down one case and then opened another used to land part way down the new case. Every case screen opens at its top."""
    base, _ = public
    first, second = CASES["DD-19"], CASES["DD-06"]  # DD-06 last: its chase draft is known to name the client in an h2
    ctx, net = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page()
        page.goto(f"{base}/demo#/job/{first['job_id']}/review")
        page.wait_for_selector("section[aria-label='Finding']")
        wait_for_case_heading(page, first["client"], "the first case opens")
        page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
        down = page.evaluate("() => window.scrollY")
        assert down > 100, f"the first case must be scrolled down for this test to mean anything (scrollY {down})"
        page.goto(f"{base}/demo#/job/{second['job_id']}/review")  # only the fragment changes, as with every link inside the screen
        wait_for_case_heading(page, second["client"], "the second case opens")
        page.wait_for_selector("section[aria-label='Finding']")
        assert page.evaluate("() => window.scrollY") == 0, "the next case opens at its top, not where the last one was scrolled to"
        page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
        page.goto(f"{base}/demo#/job/{second['job_id']}/draft")  # the same case's chase draft is a new screen too
        page.wait_for_selector(f"h2:has-text('{second['client']}')")
        assert page.evaluate("() => window.scrollY") == 0, "the chase draft opens at its top"
        assert net["blocked"] == []
    finally:
        ctx.close()


@pytest.fixture
def launch():
    """The site exactly as render.yaml starts it (pilot form off, proxy trusted, no database), with the launch limits: Settings' defaults."""
    from public.settings import from_env

    app = P.create_public_app(
        from_env({"MDA_PUBLIC_DEMO": "1", "MDA_TRUST_PROXY": "1", "MDA_MAINTENANCE": "0", "DOCSDUE_PILOT_FORM": "off", "DOCSDUE_FORM_SECRET": "l" * 40})
    )
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    for _ in range(200):
        if srv.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    t.join(10)


def test_a_tour_of_every_sample_case_at_the_launch_limits_meets_no_429_no_404_and_no_console_error(launch, browser):
    """One visitor at the launch limits reads every public page, then the review and the draft of all 21 sample cases, then the queue and
    the clients list: well over the 72 requests that used to meet 429. Not one answer is 4xx or 5xx, nothing is logged as an error in the
    console, no preview picture is asked for (the sample's uploads have none: preview_status is not "ready"), and every case with a document
    shows "No preview for this sample." where the picture would be."""
    ctx, net = guarded(browser, "desktop")
    statuses, errors, previews = [], [], []
    ctx.on("response", lambda r: statuses.append((r.status, r.url.replace(launch, ""))))
    ctx.on("request", lambda r: previews.append(r.url) if "/previews/" in r.url else None)
    try:
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        for path in ("/", "/trust", "/privacy", "/cookies", "/terms", "/refunds", "/accessibility", "/pilot"):
            page.goto(launch + path)
            page.wait_for_selector("h1")
        page.goto(launch + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        with_doc = 0
        for c in SNAP["cases"]:
            print(f"tour: {c['id']} {c['client']}", flush=True)  # so a timeout names the case it died on
            page.goto(launch + f"/demo#/job/{c['job_id']}/review")
            try:
                page.wait_for_function(
                    "(n) => location.hash.endsWith('/review') && document.querySelector('main h1')?.textContent === n "
                    "&& document.querySelector(\"section[aria-label='Finding']\")",
                    arg=c["client"],
                )
            except Exception as e:
                heading = page.locator("main h1").first.inner_text() if page.locator("main h1").count() else "(none)"
                raise AssertionError(f"{c['id']} did not render: heading is {heading!r}, expected {c['client']!r}") from e
            page.wait_for_selector(".docpane .dochead")  # the document pane is drawn (with a document, or the checklist item)
            page.wait_for_function("() => !document.querySelector('.page-img .loading')")
            if page.locator(".page-img").count():
                with_doc += 1
                note = page.locator(".page-img [data-no-preview]")
                assert note.count() == 1 and note.is_visible() and note.inner_text() == "No preview for this sample.", c["id"]
                assert page.locator(".page-img img").count() == 0, c["id"]
            page.goto(launch + f"/demo#/job/{c['job_id']}/draft")
            page.wait_for_selector("main h1:has-text('Chase draft')")
        page.goto(launch + "/demo#/clients")
        page.wait_for_selector("#client-rows li[data-client]")
        page.goto(launch + "/demo")
        page.wait_for_selector("ol#rows li[data-job]")
        page.wait_for_timeout(300)
        bad = [s for s in statuses if s[0] >= 400]
        assert len(statuses) > 150 and bad == [], (len(statuses), bad[:10])
        assert errors == [] and previews == [], (errors[:5], previews[:5])
        queue = {r["id"]: r for r in SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]}
        assert with_doc == sum(1 for c in SNAP["cases"] if queue[c["job_id"]]["exception"].get("document")) > 0, (
            f"every case whose queue row names a document was checked ({with_doc})"
        )
        assert net["blocked"] == []
    finally:
        ctx.close()
