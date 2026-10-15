"""The review screen's edge-case states, in a real browser (Playwright Chromium) against the real apps under uvicorn, using route interception and
browser emulation only (no server change): the public demo, and the staff review screen (/review) on a real database for the sign-in case.

Checked: offline says so, keeps a screen that loaded as it is (nothing typed is lost) and loads what did not once the browser is back online; a
screen that did not load says what happened, that nothing was changed, and offers Try again, which works; a job that is not in the demo says so
with the way back to the queue; a write that got no clear answer says it may not have been saved; a sign-in that ended says nothing decided is
lost and what to do; an empty list offers a button for each filter hiding everything, and focus lands in the list it brings back; long,
right-to-left and direction-overriding names never push the page sideways at 320, 390 or 1280 px, are isolated from the screen's own words, are
cut with an ellipsis in rows and wrap in headings; reduced motion stops the dialogs' fade; forced colours keep the selected row and the pressed
lane visible; a right-to-left page still works. Run: pytest tests/test_states_ui_browser.py."""
import json, pathlib
import pytest
import mda_support as M
from mdb import seed
from test_staff_ui_browser import browser, axe, no_sideways, ui                    # noqa: F401 (fixtures)
from test_public_ui_browser import public, SNAP                                    # noqa: F401 (fixtures)
from test_handoff_ui_browser import guarded
from test_isolation import A

ROOT = pathlib.Path(__file__).resolve().parents[1]
QPATH = f"/v1/tenants/{SNAP['tenant_id']}/queue"
LONG = "Harrowgate Joinery and Architectural Salvage of the North Riding and the Vale of York Holdings Limited (trading as Harrowgate Joinery)"
ARABIC = "شركة النور للمحاسبة والاستشارات المحدودة"
OVERRIDE = "Evil ‮FDP.exe Supplies Ltd"


def demo(page, base, path="/demo", ready="ol#rows li[data-job]"):
    page.goto(base + path); page.wait_for_selector(ready)


def states(page): return page.locator("#states")


def fail(route, status=500): route.fulfill(status=status, content_type="application/json", body=json.dumps({"error": "internal"}))


# ============================================================================================ offline
def test_offline_says_so_keeps_what_loaded_and_loads_the_rest_when_back(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
        demo(page, base)
        page.fill("#q-search", "fen")
        ctx.set_offline(True)
        page.wait_for_selector("#states [data-state='offline']")
        assert states(page).inner_text().startswith("You're offline. Anything that did not load will load again when you're back.")
        assert states(page).get_attribute("aria-live") == "polite"
        ctx.set_offline(False); page.wait_for_selector("#states [data-state='offline']", state="detached")
        assert page.input_value("#q-search") == "fen", "a screen that loaded is left alone: nothing typed is lost"
        ctx.set_offline(True); page.wait_for_selector("#states [data-state='offline']")
        page.evaluate("location.hash = '#/clients'")
        page.wait_for_selector("text=Could not load clients: You're offline, so this could not load. Nothing is lost; it loads again when you're back.")
        assert page.locator("#states [data-state='failed']").count() == 0, "while offline, the offline line says it all"
        ctx.set_offline(False)
        page.wait_for_selector("#client-rows li[data-client]")                # back online: what did not load loads by itself
        assert page.locator("#states p").count() == 0 and errors == []
    finally: ctx.close()


# ============================================================================================ a screen that did not load; a write without a clear answer
@pytest.mark.parametrize("width", ["phone", "desktop"])
def test_a_screen_that_did_not_load_says_what_happened_and_try_again_works(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)
    try:
        page = ctx.new_page()
        page.route("**/v1/tenants/*/clients?limit=200", lambda r: fail(r))
        demo(page, base, "/demo#/clients", "text=Could not load clients")
        view = "Could not load clients: The server had a problem (HTTP 500). Nothing was changed. Try again in a moment."
        assert page.locator(f"text={view}").count() == 1
        line = page.locator("#states [data-state='failed']")
        assert line.inner_text().startswith("This screen did not load completely.\nTry again") or line.inner_text() == "This screen did not load completely.\nTry again", line.inner_text()
        assert "HTTP 500" not in line.inner_text(), "the screen already says what happened: the line does not say it twice"
        axe(page, "states-failed", width); no_sideways(page)
        page.unroute("**/v1/tenants/*/clients?limit=200")
        line.locator("button", has_text="Try again").click()
        page.wait_for_selector("#client-rows li[data-client]")
        assert page.locator("#states p").count() == 0, "the line goes once the screen loads"
        assert net["blocked"] == []
    finally: ctx.close()


def test_a_screen_whose_request_got_no_answer_says_so(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        job = SNAP["responses"][QPATH]["json"]["items"][0]["id"]
        page.route(f"**/jobs/{job}", lambda r: r.abort())
        page.evaluate(f"location.hash = '#/job/{job}/review'")
        page.wait_for_selector("text=The server did not answer. Nothing was changed. Try again in a moment.")
        assert page.locator("#states [data-state='failed'] button", has_text="Try again").count() == 1
    finally: ctx.close()


def test_a_part_the_screen_does_not_mention_is_named_in_the_line(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        wrong = next(x for x in SNAP["responses"][QPATH]["json"]["items"] if x["exception"]["code"] == "wrong_period")
        page.route("**/extraction", lambda r: fail(r))                         # the evidence page carries on without the extracted values
        page.evaluate(f"location.hash = '#/job/{wrong['id']}/review'")
        page.wait_for_selector("section[aria-label='Finding']")
        line = page.locator("#states [data-state='failed']")
        line.wait_for()
        assert "The server had a problem (HTTP 500). Nothing was changed." in line.inner_text(), "the screen says nothing about it, so the line does"
    finally: ctx.close()


def test_a_write_without_a_clear_answer_says_it_may_not_have_been_saved(ui, browser):
    base, jid = ui
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page()
        page.goto(f"{base}/review#token={M.KEYS.mint(seed.user_id(A, 'reviewer'))}"); page.wait_for_selector("ol#rows li[data-job]")
        page.goto(f"{base}/review#/job/{jid}/draft"); page.wait_for_selector("button:has-text('Make a draft from the checklist')")
        page.route(f"**/jobs/{jid}/drafts", lambda r: r.abort() if r.request.method == "POST" else r.continue_())
        page.click("button:has-text('Make a draft from the checklist')")
        page.wait_for_selector("#status .error")
        assert page.locator("#status").inner_text() == "The server did not answer. It may not have been saved: reload this screen to check before you try again."
        assert page.locator("#states p").count() == 0, "a decision that failed is reported where it was made, not as a screen that did not load"
    finally: ctx.close()


# ============================================================================================ not in the demo
def test_a_job_that_is_not_in_the_demo_says_so_with_the_way_back(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        page.evaluate("location.hash = '#/job/00000000-0000-4000-8000-000000000000/review'")
        page.wait_for_selector("text=This is not in the demo dataset.")
        line = page.locator("#states [data-state='not-found']")
        assert line.inner_text().startswith("This job is not in the demo dataset.")
        line.locator("a", has_text="Back to the queue").click(); page.wait_for_selector("ol#rows li[data-job]")
        assert page.locator("#states p").count() == 0
    finally: ctx.close()


# ============================================================================================ the sign-in ended (staff screen)
def test_a_sign_in_that_ended_says_nothing_is_lost_and_what_to_do(ui, browser):
    base, jid = ui
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page()
        page.goto(f"{base}/review#token={M.KEYS.mint(seed.user_id(A, 'reviewer'))}"); page.wait_for_selector("ol#rows li[data-job]")
        page.route(f"**/jobs/{jid}", lambda r: fail(r, 401))
        page.evaluate(f"location.hash = '#/job/{jid}/review'")
        page.wait_for_selector("#states [data-state='signed-out']")
        assert page.locator("#states").inner_text().startswith("Your sign-in has ended. Nothing you decided is lost. Open a new sign-in link to carry on.")
        assert page.locator("#states [data-state='failed']").count() == 0, "one line: the sign-in, not a second failure"
    finally: ctx.close()


# ============================================================================================ empty lists
def test_an_empty_list_offers_a_button_for_each_filter_hiding_everything(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        labels = lambda n: (page.wait_for_function(f"document.querySelectorAll('ol#rows li.empty button').length === {n}"),
                            page.eval_on_selector_all("ol#rows li.empty button", "els => els.map(e => e.textContent)"))[1]
        page.fill("#q-search", "zzzz")
        empty = page.locator("ol#rows li.empty")
        assert labels(1) == ["Clear the search"] and empty.inner_text().startswith("No job matches these filters.")
        empty.locator("button").click(); page.wait_for_selector("ol#rows li[data-job]")
        assert page.input_value("#q-search") == "" and page.locator("ol#rows li[data-job]").count() == len(SNAP["responses"][QPATH]["json"]["items"])
        page.wait_for_function("document.activeElement && document.activeElement.classList.contains('rowbtn')"), "focus lands in the list it brought back"
        page.locator(".lanes button[data-lane='not_delivered']").click()
        page.wait_for_selector(".lanes button[data-lane='not_delivered'][aria-pressed='true']")    # the lane's own redraw has finished
        page.fill("#q-search", "fenwick")
        assert labels(2) == ["Clear the search", "Show all lanes"]
        page.locator("ol#rows li.empty button", has_text="Show all lanes").click(); page.wait_for_selector("ol#rows li[data-job]")
        assert all("Fenwick" in t for t in page.locator("ol#rows li[data-job] .name").all_inner_texts()), "the search stays; the lane goes"
    finally: ctx.close()


# ============================================================================================ long, right-to-left and overriding names
def test_long_and_right_to_left_names_never_push_the_page_sideways(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page()
        def queue(route):
            data = json.loads(json.dumps(SNAP["responses"][QPATH]["json"]))
            for item, name in zip(data["items"], (LONG, ARABIC, OVERRIDE)): item["client"] = name
            route.fulfill(status=200, content_type="application/json", body=json.dumps(data))
        page.route("**" + QPATH, queue)
        demo(page, base)
        for w, hgt in ((320, 640), (390, 844), (1280, 900)):
            page.set_viewport_size({"width": w, "height": hgt}); page.wait_for_timeout(100)
            no_sideways(page)
            cut = page.evaluate("(() => { const n = document.querySelector('ol#rows li[data-job] .name'); return [n.scrollWidth > n.clientWidth, getComputedStyle(n).textOverflow, getComputedStyle(n).unicodeBidi]; })()")
            assert cut == [True, "ellipsis", "plaintext"], (w, cut)
            heading = page.evaluate("(() => { const h = document.querySelector('#preview h2'); return [h.scrollWidth <= h.clientWidth + 1, h.getBoundingClientRect().height > 30]; })()")
            assert heading == [True, True], (w, "the full name wraps in the heading", heading)
        for i in (1, 2):                                                       # the right-to-left name and the overriding one keep the row's own order
            row = page.locator("ol#rows li[data-job]").nth(i)
            name, chip = row.locator(".name").bounding_box(), row.locator(".chip").bounding_box()
            assert chip["x"] >= name["x"] + name["width"] - 1, (i, "the status stays after the name")
            assert row.locator(".chip").inner_text() == SNAP["responses"][QPATH]["json"]["items"][i]["exception"]["chip"]
    finally: ctx.close()


# ============================================================================================ reduced motion, forced colours, a right-to-left page
def test_reduced_motion_stops_the_fade_and_forced_colours_keep_the_selection_visible(public, browser):
    base, _ = public
    calm = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    try:
        page = calm.new_page(); demo(page, base)
        page.keyboard.press("?"); page.wait_for_selector("dialog#keysheet[open]")
        assert page.evaluate("getComputedStyle(document.getElementById('keysheet')).animationName") == "none", "no fade with reduced motion"
    finally: calm.close()
    contrast = browser.new_context(viewport={"width": 1280, "height": 900}, forced_colors="active")
    try:
        page = contrast.new_page(); demo(page, base)
        assert page.evaluate("matchMedia('(forced-colors: active)').matches")
        assert page.evaluate("getComputedStyle(document.querySelector('ol#rows li[data-selected=true]')).outlineStyle") == "solid", "the selected row keeps a mark"
        page.locator(".lanes button").first.click()
        assert page.evaluate("getComputedStyle(document.querySelector('.lanes button[aria-pressed=true]')).outlineStyle") == "solid", "the pressed lane keeps a mark"
    finally: contrast.close()


@pytest.mark.parametrize("width", ["phone", "desktop"])
def test_a_right_to_left_page_still_works(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width)
    try:
        page = ctx.new_page(); demo(page, base)
        page.evaluate("document.documentElement.dir = 'rtl'"); page.wait_for_timeout(100)
        no_sideways(page)
        assert "-3px" in page.evaluate("getComputedStyle(document.querySelector('ol#rows li[data-selected=true]')).boxShadow"), "the selection bar is on the reading side"
        first = page.locator("ol#rows li[data-selected='true']").get_attribute("data-job")
        page.keyboard.press("j"); assert page.locator("ol#rows li[data-selected='true']").get_attribute("data-job") != first
        page.keyboard.press("Control+KeyK"); page.wait_for_selector("dialog#palette[open]"); no_sideways(page)
        page.keyboard.press("Escape"); page.wait_for_selector("dialog#palette[open]", state="detached")
        page.keyboard.press("?"); page.wait_for_selector("dialog#keysheet[open]"); no_sideways(page)
        page.keyboard.press("Escape"); page.wait_for_selector("dialog#keysheet[open]", state="detached")
    finally: ctx.close()


# ============================================================================================ static
def test_the_states_module_inserts_text_only_stores_nothing_and_makes_no_request():
    js = (ROOT / "src/api/static/review/states.js").read_text()
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource",
                   "localStorage", "sessionStorage", "document.cookie", "indexedDB", "caches."):
        assert banned not in js, f"states.js uses {banned}"
    css = (ROOT / "src/api/static/review/states.css").read_text()
    assert "url(" not in css and "@import" not in css
