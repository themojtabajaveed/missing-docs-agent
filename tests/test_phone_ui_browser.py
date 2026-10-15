"""The review screen on a phone (UX_PLAN.md P2.3, UX_10_OF_10 W1), in a real browser (Playwright Chromium) against the public demo under uvicorn.

Checked at 390 px and 320 px: on every screen the rail is a tab bar along the bottom with its five places (Queue, Clients, Drafts, History,
Shortcuts), each at least 48 px tall and inside the screen; the page ends above the bar; whatever Tab reaches is never under the bar (WCAG 2.2
2.4.11); the undo notice sits above it; nothing scrolls sideways; and at 1280 px the rail is still the column on the left. The UX P1 work's
decision bar (.actionbar), which this base does not have yet, gets 48 px buttons on a phone and stays in the page's flow: the rule is checked
here as written, and measured in a browser on a merge with that work (artifacts/ux/b5-phone/RESULTS.md). Run: pytest tests/test_phone_ui_browser.py."""
import pathlib, re
import pytest
from test_staff_ui_browser import browser, axe, no_sideways                       # noqa: F401 (fixtures)
from test_public_ui_browser import public, SNAP                                    # noqa: F401 (fixtures)
from test_keys_ui_browser import demo
from test_keyboard_flow_ui_browser import walk, STOP                               # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUEUE = SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
WRONG_PERIOD = next(x["id"] for x in QUEUE if x["exception"]["code"] == "wrong_period")
NOT_DELIVERED = next(x["id"] for x in QUEUE if x["lane"] == "not_delivered")
SCREENS = (("/demo#/queue", "ol#rows li[data-job]"), ("/demo#/clients", "#client-rows li[data-client]"), (f"/demo#/job/{WRONG_PERIOD}/review", "section[aria-label='Finding']"),
           (f"/demo#/job/{NOT_DELIVERED}/draft", "#chain .steps"), ("/demo#/drafts", "table.simple"), ("/demo#/history", "main h1"))
BAR = r"""() => { const r = document.querySelector('.rail').getBoundingClientRect();
  const items = [...document.querySelectorAll('.rail a, .rail .keys-btn')].map(e => { const b = e.getBoundingClientRect(); return { name: e.innerText.trim().split("\n").pop().trim(), h: b.height, l: b.left, r: b.right }; });
  return { top: r.top, bottom: r.bottom, left: r.left, width: r.width, vh: innerHeight, vw: innerWidth, items }; }"""


@pytest.mark.parametrize("w,hgt", [(390, 844), (320, 640)])
def test_the_rail_is_a_tab_bar_along_the_bottom_on_every_screen(public, browser, w, hgt):
    base, _ = public
    ctx = browser.new_context(viewport={"width": w, "height": hgt}, bypass_csp=True)
    try:
        page = ctx.new_page()
        for path, ready in SCREENS:
            page.goto(base + path); page.wait_for_selector(ready)
            bar = page.evaluate(BAR)
            assert abs(bar["bottom"] - bar["vh"]) <= 1 and bar["top"] > bar["vh"] * .8, (path, "the bar is along the bottom", bar)
            assert [i["name"] for i in bar["items"]] == ["Queue", "Clients", "Drafts", "History", "Shortcuts"], bar["items"]
            assert all(i["h"] >= 48 and i["l"] >= 0 and i["r"] <= bar["vw"] + 1 for i in bar["items"]), (path, "every place at least 48 px tall, inside the screen")
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            last = page.evaluate("(() => { const f = document.querySelector('.foot'); return f.getBoundingClientRect().bottom; })()")
            assert last <= bar["top"] + 1, (path, "the page ends above the bar, so nothing is hidden under it")
            no_sideways(page)
        page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        axe(page, "phone-queue", f"{w}")
    finally: ctx.close()


@pytest.mark.parametrize("w,hgt", [(390, 844), (320, 640)])
def test_nothing_tab_reaches_is_under_the_bar_and_the_undo_notice_sits_above_it(public, browser, w, hgt):
    base, _ = public
    ctx = browser.new_context(viewport={"width": w, "height": hgt})
    try:
        page = ctx.new_page()
        for path, ready in SCREENS[:4]:
            page.goto(base + path); page.wait_for_selector(ready)
            page.evaluate("document.getElementById('main').focus()")
            for back in (False, True):
                stops = walk(page, back)
                hidden = [s["name"] for s in stops if not s["seen"]]
                assert not hidden, f"{path} at {w} px: under the tab bar when focused: {hidden}"
        page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        page.fill("#q-search", "fen"); page.keyboard.press("Escape"); page.wait_for_selector("#toast:not([hidden])")
        notice, bar = page.locator("#toast p").bounding_box(), page.evaluate(BAR)
        assert notice["y"] + notice["height"] <= bar["top"], "the undo notice sits above the tab bar"
    finally: ctx.close()


def test_wider_screens_keep_the_rail_on_the_left(public, browser):
    base, _ = public
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    try:
        page = ctx.new_page(); demo(page, base)
        bar = page.evaluate(BAR)
        assert bar["left"] == 0 and bar["width"] < 100 and bar["top"] < 100 and bar["bottom"] - bar["top"] > bar["vh"] / 2, ("the column on the left, as before", bar)
    finally: ctx.close()


def test_the_decision_bar_buttons_are_48_px_and_the_bar_stays_in_the_flow():
    css = (ROOT / "src/api/static/review/phone.css").read_text()
    phone = css[css.index("@media (max-width: 640px)"):css.index("@media (max-width: 360px)")]
    assert ".actionbar button, .actionbar .btn, .actionbar .quiet button, .actionbar .main > * { min-height: 48px; }" in phone, \
        "every decision button at least 48 px tall, as specific as the UX P1 rules that set 32 and 44 px"
    assert not re.search(r"\.actionbar[^{}]*\{[^}]*position:\s*(sticky|fixed)", css), "the decision bar stays in the page's flow (RESULTS.md says why)"
    assert "url(" not in css and "@import" not in css
