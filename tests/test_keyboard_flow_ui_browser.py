"""The keyboard flow of the review screen, in a real browser (Playwright Chromium) against the real apps under uvicorn: the public demo and the
staff review screen (/review) on a real database.

Checked: the command palette (Ctrl K) is a modal dialog with a labelled combobox and a grouped listbox (Go to, Actions, Jobs, Clients) whose
commands show their keys as they are now; the arrow keys move and wrap, Enter opens, a search with no match says so, Esc and Ctrl K close it and
focus goes back; it works with single-key shortcuts off and can turn them off itself. The job list is one Tab stop: only the selected row's two
controls are in the Tab order, the arrows, Home and End move the selection with focus following it, Enter opens the row, and a redraw never drops
focus. G then Q / C / D / H go places within 1.5 s; X selects a job for export; both follow the switch. On every screen a Tab walk comes back round
(no keyboard trap) and every stop has a visible focus indicator that nothing covers; the dialogs keep focus inside until Esc. On the staff screen,
A only moves focus to Approve: the draft is approved only by the Enter that follows. Run: pytest tests/test_keyboard_flow_ui_browser.py."""
import pytest
import mda_support as M
from mdb import seed
from test_staff_ui_browser import browser, axe, no_sideways, ui, H                 # noqa: F401 (fixtures)
from test_public_ui_browser import public, SNAP, methods                           # noqa: F401 (fixtures)
from test_handoff_ui_browser import guarded
from test_upload_page_browser import WIDTHS
from test_isolation import TA, A
from test_keys_ui_browser import demo, state, open_sheet, close_sheet, flip, device_storage

QUEUE = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
WRONG_PERIOD = next(x for x in QUEUE if x["exception"]["code"] == "wrong_period")
NOT_DELIVERED = next(x["id"] for x in QUEUE if x["lane"] == "not_delivered")
STOP = """() => {
  const el = document.activeElement;
  if (!el || el === document.body || el === document.documentElement) return null;
  const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
  const ring = (cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) >= 2) || (cs.boxShadow && cs.boxShadow !== "none");
  const pts = [[r.left + r.width / 2, r.top + r.height / 2], [r.left + 2, r.top + 2], [r.right - 2, r.top + 2], [r.left + 2, r.bottom - 2], [r.right - 2, r.bottom - 2]];
  const seen = pts.some(([x, y]) => { if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return false; const hit = document.elementFromPoint(x, y);
    return !!hit && (hit === el || el.contains(hit) || hit.contains(el)); });
  const name = (el.getAttribute("aria-label") || el.innerText || el.value || el.id || el.tagName).trim().replace(/\\s+/g, " ").slice(0, 40);
  return { key: el.tagName + "#" + el.id + "|" + name + "|" + Math.round(r.top + scrollY) + "|" + Math.round(r.left), name, ring, seen, inRows: !!el.closest("#rows") };
}"""


def palette(page):
    page.keyboard.press("Control+KeyK"); page.wait_for_selector("dialog#palette[open]")
    assert page.evaluate("document.activeElement.id") == "pal-input"


def options(page): return page.eval_on_selector_all("#pal-list [role=option]", "els => els.map(e => e.querySelector('.pal-label').textContent)")
def groups(page): return page.eval_on_selector_all("#pal-list [role=group]", "els => els.map(g => document.getElementById(g.getAttribute('aria-labelledby')).textContent)")
def active(page): return page.evaluate("(() => { const id = document.getElementById('pal-input').getAttribute('aria-activedescendant'); const o = id && document.getElementById(id); "
                                       "return o && o.getAttribute('aria-selected') === 'true' ? o.querySelector('.pal-label').textContent : null; })()")
def selected_index(page): return page.evaluate("[...document.querySelectorAll('ol#rows li')].findIndex(li => li.dataset.selected === 'true')")


def walk(page, back=False, cap=140):
    """Tab (or Shift+Tab) from where focus is until it comes back round. Returns the stops; fails on a trap (focus stuck) or a cap overrun."""
    stops, seen = [], set()
    for _ in range(cap):
        page.keyboard.press("Shift+Tab" if back else "Tab")
        st = page.evaluate(STOP)
        if st is None: continue
        if st["key"] in seen: return stops
        seen.add(st["key"]); stops.append(st)
    raise AssertionError(f"Tab did not come back round within {cap} stops (a keyboard trap?): {[s['name'] for s in stops[-5:]]}")


# ============================================================================================ the command palette
@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_palette_finds_jobs_clients_and_commands_and_gives_focus_back(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)                           # bypass ONLY so axe can be injected; the CSP is tested in M10
    seen = methods(ctx)
    try:
        page = ctx.new_page(); errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
        demo(page, base)
        page.click("#q-search")
        palette(page)                                                          # Ctrl K works from inside a text field too
        box = page.locator("#pal-input")
        assert box.get_attribute("role") == "combobox" and box.get_attribute("aria-expanded") == "true" and box.get_attribute("aria-controls") == "pal-list"
        assert page.locator("dialog#palette").get_attribute("aria-label") == "Command palette" and page.locator("#pal-list").get_attribute("role") == "listbox"
        assert groups(page) == ["Go to", "Actions", "Jobs"], "clients appear once you type"
        row = lambda label: page.locator("#pal-list [role=option]", has=page.locator(".pal-label", has_text=label)).first
        assert row("Clients").locator(".pal-keys").inner_text() == "G then C" and row("Search").locator(".pal-keys").inner_text() == "/"
        assert active(page) == options(page)[0]
        page.keyboard.press("ArrowDown"); assert active(page) == options(page)[1]
        page.keyboard.press("ArrowUp"); page.keyboard.press("ArrowUp"); assert active(page) == options(page)[-1], "the ends wrap round"
        page.wait_for_timeout(250); axe(page, "keys-palette", width); no_sideways(page)
        for _ in range(3): page.keyboard.press("Tab")                         # a modal dialog keeps focus inside it until Esc
        assert page.evaluate("document.getElementById('palette').contains(document.activeElement)")
        page.locator("#pal-input").focus(); page.keyboard.type("fenwick")
        assert groups(page) == ["Jobs", "Clients"] and set(options(page)) == {"Fenwick Bakery Ltd"}
        page.wait_for_function("document.querySelector('#palette [role=status]').textContent === '2 results'")
        page.keyboard.press("Escape"); page.wait_for_selector("dialog#palette[open]", state="detached")
        assert page.evaluate("document.activeElement.id") == "q-search", "focus goes back to where it was"
        page.keyboard.press("Escape")
        palette(page); page.keyboard.type("zzqx")
        assert page.locator("#pal-list").is_hidden() and box.get_attribute("aria-expanded") == "false" and box.get_attribute("aria-activedescendant") is None
        assert page.locator(".pal-empty").inner_text().startswith("Nothing matches “zzqx”.")
        page.keyboard.press("Control+KeyK"); page.wait_for_selector("dialog#palette[open]", state="detached")          # the same key closes it
        palette(page); page.keyboard.type(WRONG_PERIOD["client"]); page.keyboard.press("Enter")
        page.wait_for_selector("section[aria-label='Finding']")
        assert page.url.endswith(f"#/job/{WRONG_PERIOD['id']}/review"), "choosing a job opens its evidence"
        palette(page); page.keyboard.type("go clients"); page.keyboard.press("Enter"); page.wait_for_selector("#client-rows li[data-client]")
        palette(page); page.keyboard.type("search"); page.keyboard.press("Enter")
        page.wait_for_timeout(150); assert page.evaluate("document.activeElement.id") == "c-search", "a command's own focus is kept: the palette does not take it back"
        page.keyboard.press("Escape")
        palette(page); page.keyboard.type("single-key"); assert options(page) == ["Turn single-key shortcuts off"]
        page.keyboard.press("Enter"); page.wait_for_function("window.DocsDueKeys.prefs().single === false")
        palette(page)                                                          # Ctrl K is not a character key: it still works
        assert row("Clients").locator(".pal-keys").count() == 0, "a key that is off is not offered"
        page.keyboard.type("single-key"); assert options(page) == ["Turn single-key shortcuts on"]
        page.keyboard.press("Enter"); page.wait_for_function("window.DocsDueKeys.prefs().single === true")
        assert set(seen) == {"GET"} and device_storage(page)["local"] == 0 and errors == [] and net["blocked"] == []
    finally: ctx.close()


# ============================================================================================ the job list: one Tab stop, the arrows inside
@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_job_list_is_one_tab_stop_with_the_arrows_inside(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width)
    try:
        page = ctx.new_page(); demo(page, base)
        tabbable = page.evaluate("[...document.querySelectorAll('#rows button, #rows input')].filter(e => e.tabIndex >= 0).map(e => e.closest('li').dataset.selected)")
        assert tabbable == ["true", "true"], "only the selected row's checkbox and button are in the Tab order"
        page.evaluate("document.getElementById('main').focus()")
        assert sum(s["inRows"] for s in walk(page)) == 2, "a Tab walk meets the list twice, not 40 times"
        page.locator("ol#rows li[data-job]").nth(2).locator(".rowbtn").click()
        assert selected_index(page) == 2 and page.evaluate("document.activeElement.closest('li').dataset.selected") == "true", "a redraw keeps focus on the row"
        for key, want in (("ArrowDown", 3), ("ArrowDown", 4), ("ArrowUp", 3), ("End", len(QUEUE) - 1), ("Home", 0)):
            page.keyboard.press(key)
            assert selected_index(page) == want and page.evaluate("document.activeElement.classList.contains('rowbtn') && document.activeElement.closest('li').dataset.selected") == "true", key
        page.keyboard.press("Tab"); assert not page.evaluate("!!document.activeElement.closest('#rows')"), "Tab leaves the list for the next control"
        page.keyboard.press("Shift+Tab"); assert page.evaluate("document.activeElement.classList.contains('rowbtn')")
        page.keyboard.press("Shift+Tab"); assert page.evaluate("document.activeElement.type") == "checkbox"
        page.keyboard.press("ArrowDown"); assert selected_index(page) == 1 and page.evaluate("document.activeElement.type") == "checkbox", "from the checkbox, focus follows to the next checkbox"
        page.keyboard.press("Space"); assert page.locator(".list-head .bulk button").inner_text() == "Export selected (1) as CSV"
        flip(page)                                                             # single keys off: the arrows, Home, End and Enter are not character keys
        page.locator("ol#rows li[data-job]").nth(5).locator(".rowbtn").click(); page.keyboard.press("ArrowDown"); assert selected_index(page) == 6
        job = page.evaluate("document.querySelector('ol#rows li[data-selected=true]').dataset.job")
        page.keyboard.press("Enter"); page.wait_for_selector("a.crumb")
        assert page.url.endswith(f"#/job/{job}/review"), "Enter on a row opens that job"
    finally: ctx.close()


# ============================================================================================ sequences and X follow the switch
def test_go_to_sequences_and_x_follow_the_switch(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        for second, ready, end in (("c", "#client-rows li[data-client]", "#/clients"), ("h", "main h1:text-is('History')", "#/history"),
                                   ("d", "main h1:text-is('Chase drafts')", "#/drafts"), ("q", "ol#rows li[data-job]", "#/queue")):
            page.keyboard.press("g"); page.keyboard.press(second); page.wait_for_selector(ready)
            assert page.url.endswith(end), (second, page.url)
        first = state(page)["selected"]
        page.keyboard.press("g"); page.keyboard.press("j"); assert state(page)["selected"] != first, "G then a key that is no sequence: that key does its own job"
        page.keyboard.press("g"); page.wait_for_timeout(1600); page.keyboard.press("c")
        assert page.url.endswith("#/queue"), "the second key counts only within 1.5 s"
        held = []                                                              # a slow screen never draws over the one asked for after it
        page.route("**/timeline", lambda route: held.append(route))
        page.keyboard.press("g"); page.keyboard.press("h"); page.wait_for_function("location.hash === '#/history'")
        page.keyboard.press("g"); page.keyboard.press("q"); page.wait_for_function("location.hash === '#/queue'")
        page.wait_for_timeout(100); held[0].continue_(); page.unroute("**/timeline")
        page.wait_for_selector("ol#rows li[data-job]"); page.wait_for_timeout(400)
        assert page.locator("main h1").inner_text() == "Review queue", "the history that answered late did not replace the queue"
        page.keyboard.press("x"); assert page.locator(".list-head .bulk button").inner_text() == "Export selected (1) as CSV"
        page.keyboard.press("x"); assert page.locator(".list-head .bulk button").count() == 0, "X again clears it"
        open_sheet(page)
        assert page.locator("tr[data-command='go-clients'] .ks-keys").inner_text() == "G then C" and page.locator("tr[data-command='go-clients'] [data-change]").count() == 0
        close_sheet(page); flip(page)
        page.keyboard.press("g"); page.keyboard.press("c"); page.keyboard.press("x")
        assert page.url.endswith("#/queue") and page.locator(".list-head .bulk button").count() == 0, "off: no sequence, no X"
    finally: ctx.close()


# ============================================================================================ no keyboard trap, and focus always visible
@pytest.mark.parametrize("width", list(WIDTHS))
def test_every_screen_has_a_visible_focus_at_every_stop_and_no_keyboard_trap(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width)
    try:
        page = ctx.new_page()
        for path, ready in (("/demo#/queue", "ol#rows li[data-job]"), ("/demo#/clients", "#client-rows li[data-client]"),
                            (f"/demo#/job/{WRONG_PERIOD['id']}/review", "section[aria-label='Finding']"), (f"/demo#/job/{NOT_DELIVERED}/draft", "#chain .steps"),
                            ("/demo#/drafts", "table.simple"), ("/demo#/history", "main h1")):
            page.goto(base + path); page.wait_for_selector(ready)
            for back in (False, True):
                page.evaluate("document.getElementById('main').focus()")
                stops = walk(page, back)
                assert len(stops) >= 5, (path, back, len(stops))
                bad = [s["name"] for s in stops if not s["ring"] or not s["seen"]]
                assert not bad, f"{path} at {width} ({'Shift+Tab' if back else 'Tab'}): no visible focus, or covered: {bad}"
        page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        open_sheet(page)
        for _ in range(25): page.keyboard.press("Tab")
        assert page.evaluate("document.getElementById('keysheet').contains(document.activeElement)"), "the sheet keeps focus inside until Esc"
        close_sheet(page); assert page.evaluate("document.activeElement.id") == "keys-open"
    finally: ctx.close()


# ============================================================================================ A moves focus to Approve; only Enter approves
def test_a_moves_focus_to_approve_and_only_the_enter_after_it_approves(env, ui, browser):
    base, jid = ui
    api = env.client()
    ctx, net = guarded(browser, "desktop")
    try:
        page = ctx.new_page()
        page.goto(f"{base}/review#token={M.KEYS.mint(seed.user_id(A, 'reviewer'))}"); page.wait_for_selector("ol#rows li[data-job]")
        page.goto(f"{base}/review#/job/{jid}/draft"); page.click("button:has-text('Make a draft from the checklist')"); page.wait_for_selector("text=Message to approve")
        draft = lambda: api.get(f"/v1/tenants/{TA}/jobs/{jid}/drafts", headers=H()).json()["items"][0]
        page.evaluate("document.activeElement.blur()")
        page.keyboard.press("e"); page.wait_for_selector(".msg form textarea")
        assert page.evaluate("document.activeElement.closest('form') !== null"), "E opens the editor, with focus in it"
        page.keyboard.press("Escape")                                          # leaves the field; the editor stays open until Cancel
        page.click(".msg form button:has-text('Cancel')")
        page.keyboard.press("a")
        assert page.evaluate("document.activeElement.dataset.verb") == "approve" and draft()["status"] == "awaiting_approval", "A moves focus; it does not approve"
        page.keyboard.press("Enter"); page.wait_for_selector("h2:has-text('Approved message')")
        assert draft()["status"] == "approved", "the Enter after it approves"
        assert net["blocked"] == []
    finally: ctx.close()


# ============================================================================================ static: the palette inserts text only, keeps nothing, sends nothing
def test_the_palette_inserts_text_only_stores_nothing_and_makes_no_request():
    import pathlib
    js = (pathlib.Path(__file__).resolve().parents[1] / "src/api/static/review/palette.js").read_text()
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource",
                   "localStorage", "sessionStorage", "document.cookie", "indexedDB", "caches."):
        assert banned not in js, f"palette.js uses {banned}"
    shell = (pathlib.Path(__file__).resolve().parents[1] / "src/api/static/review/index.html").read_text()
    assert shell.index("/review/static/keys.js") < shell.index("/review/static/palette.js") < shell.index("/review/static/app.js"), "layer, palette, then the screen"
