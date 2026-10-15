"""Keyboard shortcuts and WCAG 2.2 2.1.4 Character Key Shortcuts (Level A), in a real browser (Playwright Chromium) against the real apps under
uvicorn: the public demo (its review screen in demo mode) and the staff review screen (/review) on a real database.

2.1.4: "If a keyboard shortcut is implemented in content using only letter (including upper- and lower-case letters), punctuation, number, or
symbol characters, then at least one of the following is true: Turn off ... Remap ... to include one or more non-printable keyboard keys (e.g.,
Ctrl, Alt) ... Active only on focus." (W3C, w3c/wcag guidelines/sc/21/character-key-shortcuts.html.)

Checked at 390 px and 1280 px: the screen's character shortcuts are exactly J, K, R, D, X, E, A, Z, /, 0-4, ? and the sequences G then Q, C, D and H;
they are on by default (the M9 behaviour, plus the keyboard flow's)
and the switch that turns them off is on every screen, reachable by Tab and by the ? key, in an accessible dialog that returns focus; switched off,
none of them does anything (Shift held or not) while Enter, Esc and Tab keep working; any of them can be remapped to a combination with Alt, which
keeps working with single keys off; clashes, Ctrl or Cmd combinations and keys with their own jobs are refused; nothing fires while typing, during
IME composition or with the sheet open; a held key repeats only J and K; the layer inserts text only and makes no request.

Where the choice is kept: the public demo stores nothing on the visitor's device, even after the setting changes (the choice lasts until a
reload; its cookies page promises no storage), while the staff screen remembers it in localStorage across a reload, writes it only while it
differs from the standard keys, and still switches for the page when the browser blocks storage. Run: pytest tests/test_keys_ui_browser.py
(MDA_BROWSER_OUT for screenshots and axe results)."""
import json, pathlib, re
import pytest
import mda_support as M
from mdb import seed
from test_staff_ui_browser import browser, axe, no_sideways, ui                    # noqa: F401 (fixtures)
from test_public_ui_browser import public, SNAP                                    # noqa: F401 (fixtures)
from test_handoff_ui_browser import guarded
from test_upload_page_browser import WIDTHS
from test_isolation import A

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHARACTER_KEYS = {"j", "k", "r", "d", "x", "e", "a", "z", "/", "1", "2", "3", "4", "0", "?"}   # every single-character shortcut the review screen has
SEQUENCES = {"g q", "g c", "g d", "g h"}                                            # and every sequence of characters
STORE = "docsdue.keys"
QUEUE = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
WRONG_PERIOD = next(x["id"] for x in QUEUE if x["exception"]["code"] == "wrong_period")
NOT_DELIVERED = next(x["id"] for x in QUEUE if x["lane"] == "not_delivered")
BLOCK_STORAGE = "for (const m of ['getItem', 'setItem', 'removeItem']) Storage.prototype[m] = function () { throw new DOMException('blocked', 'SecurityError'); };"


def demo(page, base, path="/demo"):
    page.goto(base + path); page.wait_for_selector("ol#rows li[data-job]" if path == "/demo" else "main h1, main h2")


def state(page):
    """What a shortcut could have changed: the selected job, the address, focus, an open dialog, the lanes, the search box."""
    return page.evaluate("""() => ({
        selected: (document.querySelector("ol#rows li[data-selected='true']") || {}).dataset?.job || null,
        hash: location.hash, focus: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null,
        dialog: !!document.querySelector("dialog[open]"),
        lanes: [...document.querySelectorAll(".lanes button")].map(b => b.getAttribute("aria-pressed")),
        search: (document.getElementById("q-search") || {}).value ?? null })""")


def stored(page): return page.evaluate(f"() => localStorage.getItem({STORE!r})")
def device_storage(page): return page.evaluate("() => ({ local: localStorage.length, session: sessionStorage.length, cookie: document.cookie })")
def prefs(page): return page.evaluate("window.DocsDueKeys.prefs()")


def open_sheet(page, how="button"):
    if how == "button": page.click("#keys-open")
    else: page.keyboard.press("?")
    page.wait_for_selector("dialog#keysheet[open]")
    assert page.evaluate("document.activeElement.id") == "ks-single", "the sheet opens on its switch"


def close_sheet(page):
    page.keyboard.press("Escape"); page.wait_for_selector("dialog#keysheet[open]", state="detached")


def flip(page, how="button"):
    """Open the sheet, press Space on its switch, close it."""
    open_sheet(page, how); was = page.locator("#ks-single").is_checked()
    page.keyboard.press("Space"); wait_live(page, "Single-key shortcuts are " + ("off." if was else "on."))
    close_sheet(page)


def wait_live(page, text): page.wait_for_function("(t) => document.getElementById('ks-live').textContent.includes(t)", arg=text)


# ============================================================================================ the default, and the switch on every screen
@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_standard_keys_are_on_and_the_switch_is_on_every_screen(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)                           # bypass ONLY so axe can be injected; the CSP is tested in M10
    try:
        page = ctx.new_page(); errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
        demo(page, base)
        listed = page.evaluate("window.DocsDueKeys.list()")
        chars = {b for c in listed for b in c["keys"] if len(b) == 1}
        assert chars == CHARACTER_KEYS, f"the character shortcuts are exactly the known set: {sorted(chars)}"
        assert {b for c in listed for b in c["keys"] if re.fullmatch(r"\S \S", b)} == SEQUENCES
        assert all(b in c["active"] for c in listed for b in c["keys"]), "by default every key is on (the M9 behaviour)"
        hint = page.locator("[data-keys-hint]").inner_text()
        assert hint.startswith("J / K move · Enter or R review evidence · D chase draft · / search · 1–4 lanes · 0 all"), hint
        assert page.locator(".lanes button").first.get_attribute("aria-keyshortcuts") == "1" and page.locator("#q-search").get_attribute("aria-keyshortcuts") == "/"
        first = state(page)["selected"]; page.keyboard.press("j"); assert state(page)["selected"] != first, "J moves"
        for path, ready in (("/demo#/queue", "ol#rows li[data-job]"), ("/demo#/clients", "#client-rows li[data-client]"),
                            (f"/demo#/job/{WRONG_PERIOD}/review", "section[aria-label='Finding']"), (f"/demo#/job/{NOT_DELIVERED}/draft", "#chain .steps"),
                            ("/demo#/drafts", "table.simple"), ("/demo#/history", "main h1")):
            page.goto(base + path); page.wait_for_selector(ready)
            btn = page.locator("#keys-open")
            assert btn.count() == 1 and btn.is_visible() and btn.get_attribute("aria-label") == "Keyboard shortcuts", path
            assert btn.evaluate("b => b.tabIndex") == 0 and btn.get_attribute("aria-haspopup") == "dialog"
            btn.focus(); page.keyboard.press("Enter"); page.wait_for_selector("dialog#keysheet[open]")
            assert page.evaluate("document.activeElement.getAttribute('role')") == "switch", path
            assert page.locator("#ks-single").is_checked() and page.locator("dialog#keysheet").get_attribute("aria-labelledby") == "ks-title"
            close_sheet(page)
            assert page.evaluate("document.activeElement.id") == "keys-open", f"{path}: focus goes back to the button that opened the sheet"
        page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        open_sheet(page, "key"); page.wait_for_timeout(250)                   # after the 160 ms fade
        assert "Nothing is stored on your device" in page.locator("dialog#keysheet").inner_text(), "the demo says where the choice is kept"
        axe(page, "keys-sheet", width); no_sideways(page)
        close_sheet(page)
        assert device_storage(page) == {"local": 0, "session": 0, "cookie": ""}
        assert errors == [] and net["blocked"] == []
    finally: ctx.close()


# ============================================================================================ turn off
@pytest.mark.parametrize("width", list(WIDTHS))
def test_switched_off_no_character_key_does_anything_and_the_demo_stores_nothing(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width)
    try:
        page = ctx.new_page(); demo(page, base)
        open_sheet(page, "key")
        page.keyboard.press("Space")                                           # the switch, by keyboard
        wait_live(page, "Single-key shortcuts are off.")
        assert not page.locator("#ks-single").is_checked() and page.locator(".ks-state").inner_text() == "Off"
        assert page.locator(".ks-off").count() == len(CHARACTER_KEYS) + len(SEQUENCES), "each character key and sequence is shown as off"
        close_sheet(page)
        assert all(not any(len(b) == 1 for b in c["active"]) for c in page.evaluate("window.DocsDueKeys.list()")), "no character binding is active"
        page.locator(".lanes button").nth(1).click(); page.locator("ol#rows li[data-job]").nth(1).locator(".rowbtn").click()
        before = state(page)
        assert before["lanes"][1] == "true" and before["selected"]
        for key in sorted(CHARACTER_KEYS) + ["J", "K", "R", "D"] + [k for seq in sorted(SEQUENCES) for k in seq.split()]:
            page.keyboard.press(key)
            assert state(page) == before, f"{key!r} did something with single-key shortcuts off"
        assert page.locator(".lanes button").first.get_attribute("aria-keyshortcuts") is None and page.locator(".lanes button").first.get_attribute("title") is None
        assert page.locator("[data-keys-hint]").inner_text().startswith("Single-key shortcuts are off. Enter review evidence"), page.locator("[data-keys-hint]").inner_text()
        page.evaluate("document.activeElement.blur()"); page.keyboard.press("Enter")   # keys that are not characters keep working
        page.wait_for_selector("a.crumb")
        assert re.search(r"#/job/[0-9a-f-]+/review$", page.url), page.url
        page.keyboard.press("Escape"); page.wait_for_selector("ol#rows li[data-job]")
        first = state(page)["selected"]; page.keyboard.press("j")
        assert state(page)["selected"] == first, "still off after moving between screens"
        page.evaluate("document.getElementById('main').focus()")              # where every navigation puts focus; the rail comes just before it
        for _ in range(4):                                                     # the switch is still reachable with the shortcuts off: by Tab
            page.keyboard.press("Shift+Tab")
            if page.evaluate("document.activeElement.id") == "keys-open": break
        assert page.evaluate("document.activeElement.id") == "keys-open", "Shift+Tab from the page reaches the Shortcuts button"
        page.keyboard.press("Enter"); page.wait_for_selector("dialog#keysheet[open]")
        page.keyboard.press("Space"); wait_live(page, "Single-key shortcuts are on."); close_sheet(page)
        page.keyboard.press("j"); assert state(page)["selected"] != first, "J moves again"
        flip(page)                                                             # off again, then a reload: the demo kept nothing
        assert device_storage(page) == {"local": 0, "session": 0, "cookie": ""}, "the demo stores nothing on the device, even after a change"
        page.reload(); page.wait_for_selector("ol#rows li[data-job]")
        first = state(page)["selected"]; page.keyboard.press("j")
        assert state(page)["selected"] != first and prefs(page)["single"] is True, "after a reload the demo starts with the standard keys"
        assert device_storage(page) == {"local": 0, "session": 0, "cookie": ""} and net["blocked"] == []
    finally: ctx.close()


# ============================================================================================ remap
def test_a_shortcut_remapped_to_alt_keeps_working_with_single_keys_off(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        open_sheet(page)
        page.click("[data-change='next']"); page.wait_for_selector("input[data-capture='next']")
        assert page.evaluate("document.activeElement.dataset.capture") == "next" and page.locator("input[data-capture='next']").get_attribute("aria-label") == "New key for Next job"
        page.keyboard.press("Control+KeyJ"); wait_live(page, "Ctrl combinations belong to the browser")
        page.keyboard.press("Enter"); wait_live(page, "keep their usual jobs")
        page.keyboard.press("Alt+ArrowLeft"); wait_live(page, "That key keeps its usual job")
        page.keyboard.press("k"); wait_live(page, "K is already the key for Previous job")
        assert page.locator("input[data-capture='next']").count() == 1, "a refused key leaves the choice open"
        page.keyboard.press("Alt+Shift+KeyN"); wait_live(page, "Next job: Alt Shift N.")
        assert page.evaluate("document.activeElement.dataset.change") == "next", "focus returns to the row's Change button"
        assert page.locator("tr[data-command='next'] .ks-keys").inner_text().replace("\n", "") == "Alt+Shift+N"
        assert prefs(page)["map"] == {"next": {"bind": "Alt+Shift+KeyN", "key": "N"}}
        page.click("[data-change='prev']"); page.wait_for_selector("input[data-capture='prev']")
        page.keyboard.press("Alt+Shift+KeyN"); wait_live(page, "Alt Shift N is already the key for Next job")
        page.keyboard.press("Escape"); wait_live(page, "Previous job: not changed.")
        assert page.locator("dialog#keysheet[open]").count() == 1, "Esc while choosing a key cancels the choice, not the sheet"
        assert page.locator("tr[data-command='prev'] .ks-keys").inner_text() == "K"
        page.click("[data-change='search']"); page.keyboard.press("f"); wait_live(page, "Search: F.")       # a different single letter is allowed too
        close_sheet(page)
        first = state(page)["selected"]
        page.keyboard.press("j"); assert state(page)["selected"] == first, "J is no longer Next job"
        page.keyboard.press("Alt+Shift+KeyN"); second = state(page)["selected"]; assert second != first, "Alt Shift N is"
        page.keyboard.press("f"); assert page.evaluate("document.activeElement.id") == "q-search", "F now searches"
        page.keyboard.press("Escape")
        flip(page)                                                             # single keys off
        page.keyboard.press("Alt+Shift+KeyN"); second = state(page)["selected"]                  # (clearing the search went back to the first job)
        page.keyboard.press("k"); assert state(page)["selected"] == second, "K is off"
        page.keyboard.press("f"); assert page.evaluate("document.activeElement.id") != "q-search", "the remapped single letter F follows the switch"
        page.keyboard.press("Alt+Shift+KeyN"); assert state(page)["selected"] != second, "a shortcut with Alt keeps working with single keys off"
        assert prefs(page) == {"v": 1, "single": False, "map": {"next": {"bind": "Alt+Shift+KeyN", "key": "N"}, "search": {"bind": "f", "key": "F"}}}
        open_sheet(page); page.click("#ks-reset"); wait_live(page, "The standard keys are back.")
        assert page.locator("tr[data-command='next'] .ks-keys").inner_text().startswith("J")
        assert prefs(page) == {"v": 1, "single": False, "map": {}}, "the switch stays as it was"
        assert device_storage(page)["local"] == 0, "the demo stores nothing on the device"
    finally: ctx.close()


# ============================================================================================ when no shortcut fires
def test_no_shortcut_fires_while_typing_composing_or_with_the_sheet_open_and_only_moves_repeat(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        page.click("#q-search"); page.keyboard.type("j/?1")
        s = state(page)
        assert s["search"] == "j/?1" and s["focus"] == "q-search" and not s["dialog"] and s["lanes"] == ["false"] * 4, s
        page.keyboard.press("Escape"); assert state(page)["search"] == "" and page.evaluate("document.activeElement.id") != "q-search", "Esc clears the search box"
        send = lambda key, **kw: page.evaluate("([k, o]) => document.body.dispatchEvent(new KeyboardEvent('keydown', Object.assign({ key: k, bubbles: true, cancelable: true }, o)))", [key, kw])
        first = state(page)["selected"]
        send("j", isComposing=True); assert state(page)["selected"] == first, "a key that is part of an IME composition is text"
        send("j"); second = state(page)["selected"]; assert second != first, "the same key outside a composition moves (the check above is real)"
        send("j", repeat=True); assert state(page)["selected"] != second, "holding J repeats"
        send("r", repeat=True); assert "/review" not in page.url, "holding R does not open anything again and again"
        page.keyboard.press("Alt+KeyJ"); page.keyboard.press("Control+KeyJ")                 # J with a modifier is not J
        assert state(page)["selected"] != first and "/review" not in page.url
        third = state(page)["selected"]
        open_sheet(page)
        for key in ("j", "k", "r", "d", "1", "/"): page.keyboard.press(key)
        assert page.evaluate("document.activeElement.id") == "ks-single" and page.locator("dialog#keysheet[open]").count() == 1
        close_sheet(page); assert state(page)["selected"] == third, "nothing behind the open sheet moved"
    finally: ctx.close()


# ============================================================================================ the staff screen: the same layer, remembered in this browser
def test_the_staff_screen_remembers_the_choice_in_this_browser_and_copes_with_blocked_storage(ui, browser):
    base, jid = ui
    link = f"{base}/review#token={M.KEYS.mint(seed.user_id(A, 'reviewer'))}"
    ctx, net = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(link); page.wait_for_selector(f"ol#rows li[data-job='{jid}']")
        assert page.locator("#keys-open").is_visible() and stored(page) is None, "the standard keys leave nothing in storage"
        open_sheet(page, "key")
        assert "kept in this browser only" in page.locator("dialog#keysheet").inner_text(), "the staff screen says where the choice is kept"
        page.keyboard.press("Space"); wait_live(page, "Single-key shortcuts are off."); close_sheet(page)
        assert json.loads(stored(page)) == {"v": 1, "single": False, "map": {}}
        page.keyboard.press("d"); assert "/draft" not in page.url, "D is off"
        page.locator(f"ol#rows li[data-job='{jid}'] .rowbtn").click()
        page.evaluate("document.activeElement.blur()"); page.keyboard.press("Enter"); page.wait_for_selector("text=Structured chase facts")
        page.keyboard.press("Escape"); page.wait_for_selector("ol#rows li[data-job]")
        page.reload(); page.wait_for_selector("ol#rows li[data-job]")
        first = state(page)["selected"]; page.keyboard.press("j")
        assert state(page)["selected"] == first and page.locator("[data-keys-hint]").inner_text().startswith("Single-key shortcuts are off."), "remembered after a reload"
        open_sheet(page); page.click("[data-change='next']"); page.keyboard.press("Alt+Shift+KeyN"); wait_live(page, "Next job: Alt Shift N.")
        assert json.loads(stored(page))["map"] == {"next": {"bind": "Alt+Shift+KeyN", "key": "N"}}
        page.click("#ks-reset"); wait_live(page, "The standard keys are back."); page.keyboard.press("Escape")
        flip(page)                                                             # back on, standard keys: the stored value goes
        assert stored(page) is None, "back to the standard keys: nothing left in storage"
        assert errors == [] and net["blocked"] == []
        blocked, _ = guarded(browser, "desktop")
        try:
            blocked.add_init_script(BLOCK_STORAGE)
            p2 = blocked.new_page(); errs = []; p2.on("pageerror", lambda e: errs.append(str(e)))
            p2.goto(link); p2.wait_for_selector("ol#rows li[data-job]")
            flip(p2, "key")
            first = state(p2)["selected"]; p2.keyboard.press("j")
            assert state(p2)["selected"] == first and errs == [], "storage blocked: the switch still works for this page, without an error"
        finally: blocked.close()
    finally: ctx.close()


# ============================================================================================ static: text only, no request, one place for keys
def test_the_shortcut_layer_inserts_text_only_makes_no_request_and_is_the_only_key_handler():
    js = (ROOT / "src/api/static/review/keys.js").read_text()
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource",
                   "sessionStorage", "document.cookie", "indexedDB", "caches."):
        assert banned not in js, f"keys.js uses {banned}"
    assert js.count("localStorage.") == 3, "storage is read once and written in one place (set, or remove for the standard keys)"
    assert re.search(r"if \(DEMO\) return standard;", js) and "if (!DEMO) try {" in js, "the public demo neither reads nor writes storage"
    app = (ROOT / "src/api/static/review/app.js").read_text()
    assert "keydown" not in app and "onkey" not in app.lower(), "every shortcut goes through keys.js, where the switch applies"
    css = (ROOT / "src/api/static/review/keys.css").read_text()
    assert "url(" not in css and "@import" not in css
    shell = (ROOT / "src/api/static/review/index.html").read_text()
    assert shell.index("/review/static/keys.js") < shell.index("/review/static/app.js"), "the layer loads before the screen that defines its keys"
