"""Undo for local actions (UX_PLAN.md P2.4, W2), in a real browser (Playwright Chromium) against the public demo under uvicorn.

Checked: clearing a filter (Esc in the search box, the empty list's buttons, leaving a lane by its key) shows a notice at the bottom, "Search
cleared." or "Showing all lanes.", with Undo, announced politely; Undo (or Z) puts back exactly what was cleared; the notice lasts 10 seconds,
waits while the pointer or focus is on it, and goes when the screen changes; Z follows the WCAG 2.1.4 switch while the button always works; the
palette offers it while it shows; only filters can be undone, never a decision (UX_PLAN.md C-4); the notice is accessible and never pushes the
page sideways. Run: pytest tests/test_undo_ui_browser.py."""
import pathlib, re
import pytest
from test_staff_ui_browser import browser, axe, no_sideways                       # noqa: F401 (fixtures)
from test_public_ui_browser import public, SNAP                                    # noqa: F401 (fixtures)
from test_handoff_ui_browser import guarded
from test_keys_ui_browser import demo, flip

ROOT = pathlib.Path(__file__).resolve().parents[1]
ALL = len(SNAP["responses"][f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"])


def toast(page): return page.locator("#toast")
def rows(page): return page.locator("ol#rows li[data-job]").count()


@pytest.mark.parametrize("width", ["phone", "desktop"])
def test_a_cleared_search_comes_back_with_undo(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width, bypass=True)                             # bypass ONLY so axe can be injected
    try:
        page = ctx.new_page(); demo(page, base)
        page.fill("#q-search", "fen"); assert rows(page) < ALL
        filtered = rows(page)
        page.keyboard.press("Escape")                                          # Esc in the search box clears it
        assert page.input_value("#q-search") == "" and rows(page) == ALL
        assert toast(page).is_visible() and toast(page).get_attribute("role") == "status" and toast(page).get_attribute("aria-live") == "polite"
        assert toast(page).inner_text().replace("\n", " ").startswith("Search cleared. Undo")
        axe(page, "undo-toast", width); no_sideways(page)
        toast(page).locator("button", has_text="Undo").click()
        page.wait_for_function("document.getElementById('q-search') && document.getElementById('q-search').value === 'fen'")
        assert rows(page) == filtered and toast(page).is_hidden(), "exactly what was cleared comes back"
    finally: ctx.close()


def test_leaving_a_lane_comes_back_with_z_and_the_palette_offers_it(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        page.locator(".lanes button[data-lane='not_delivered']").click()
        page.wait_for_selector(".lanes button[data-lane='not_delivered'][aria-pressed='true']")
        page.fill("#q-search", "fenwick")
        page.wait_for_selector("ol#rows li.empty button")
        page.locator("ol#rows li.empty button", has_text="Show all lanes").click()
        page.wait_for_selector("#toast:not([hidden])")
        assert toast(page).inner_text().startswith("Showing all lanes.")
        page.keyboard.press("Control+KeyK"); page.wait_for_selector("dialog#palette[open]")
        page.keyboard.type("put back"); assert "Put back the filter just cleared" in page.locator("#pal-list").inner_text()
        page.keyboard.press("Escape"); page.wait_for_selector("dialog#palette[open]", state="detached")
        page.evaluate("document.activeElement.blur()"); page.keyboard.press("z")
        page.wait_for_selector(".lanes button[data-lane='not_delivered'][aria-pressed='true']")
        assert page.input_value("#q-search") == "fenwick" and toast(page).is_hidden(), "the lane comes back, and the search stays as it was"
        page.fill("#q-search", ""); page.evaluate("document.activeElement.blur()")
        page.keyboard.press("1")                                               # lane 1 again: leaves it
        page.wait_for_selector("#toast:not([hidden])")
        assert toast(page).inner_text().startswith("Showing all lanes.") and page.locator(".lanes button[aria-pressed='true']").count() == 0
    finally: ctx.close()


def test_the_notice_lasts_ten_seconds_and_waits_while_it_has_focus(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); page.clock.install()
        demo(page, base)
        page.fill("#q-search", "fen"); page.keyboard.press("Escape"); page.wait_for_selector("#toast:not([hidden])")
        page.clock.run_for(9000); assert toast(page).is_visible()
        page.clock.run_for(1500); assert toast(page).is_hidden(), "gone after 10 seconds"
        page.fill("#q-search", "fen"); page.keyboard.press("Escape"); page.wait_for_selector("#toast:not([hidden])")
        toast(page).locator("button").focus()
        page.clock.run_for(30000); assert toast(page).is_visible(), "it waits while focus is on it"
        page.evaluate("document.getElementById('main').focus()")
        page.clock.run_for(10500); assert toast(page).is_hidden()
        page.fill("#q-search", "fen"); page.keyboard.press("Escape"); page.wait_for_selector("#toast:not([hidden])")
        page.evaluate("location.hash = '#/clients'"); page.wait_for_selector("#client-rows li[data-client]")
        assert toast(page).is_hidden(), "it goes when the screen changes"
    finally: ctx.close()


def test_z_follows_the_switch_and_the_button_always_works(public, browser):
    base, _ = public
    ctx, _ = guarded(browser, "desktop")
    try:
        page = ctx.new_page(); demo(page, base)
        flip(page)                                                             # single-key shortcuts off
        page.fill("#q-search", "fen"); page.keyboard.press("Escape"); page.wait_for_selector("#toast:not([hidden])")
        assert toast(page).locator("kbd").count() == 0, "an off key is not offered"
        page.evaluate("document.activeElement.blur()"); page.keyboard.press("z")
        assert page.input_value("#q-search") == "" and toast(page).is_visible(), "Z is a character key: off with the switch"
        toast(page).locator("button").click(); page.wait_for_function("document.getElementById('q-search').value === 'fen'")
    finally: ctx.close()


def test_only_filters_can_be_undone_never_a_decision():
    app = (ROOT / "src/api/static/review/app.js").read_text()
    texts = set(re.findall(r'cleared\("([^"]+)"', app))
    assert texts == {"Search cleared.", "Showing all lanes.", "Showing everyone's jobs.", "Showing all jobs."}, texts
    for fn in ("function act(", "function reasonForm(", "function draftEditForm(", "function answerForm(", "function editForm("):
        body = app[app.index(fn): app.index("\n  }\n", app.index(fn))]
        assert "cleared(" not in body and "undoable(" not in body, f"{fn} must not offer an undo"
    assert "undoable(" not in app.replace("States.undoable(text", ""), "the only caller is cleared(), for filters"
