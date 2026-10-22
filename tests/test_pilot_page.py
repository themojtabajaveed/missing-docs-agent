"""How the pilot works (/how-the-pilot-works) and the "Sample data" label on every demo screen (branch demo-polish-pilot).

Over HTTP: the page is linked from the main navigation on every page; it says the plain pilot steps (made-up or anonymised examples only, the
tool flags missing or wrong-period documents and drafts a chase for a person to review, a person decides, nothing is sent automatically);
it names one price, 99 GBP, and no other; it makes no AML claim and never claims compliance, accuracy, readiness for production, or that anything is live or launched;
and it shows the three-step walkthrough in order. In Chromium at 390 px and 1280 px: the page has no serious or critical axe-core violation and
does not scroll sideways, and every demo screen (queue, clients, drafts, history, evidence review, chase draft and its checklist source) shows
the "Sample data" label while the proof chain keeps its "(SYNTHETIC)" names."""
import html, json, pathlib, re
import pytest
from public import pages
from test_sample_demo import site
from test_sample_demo_browser import public                                       # noqa: F401 (fixture)
from test_staff_ui_browser import browser, axe, no_sideways                      # noqa: F401 (fixtures)
from test_handoff_ui_browser import guarded
from test_upload_page_browser import WIDTHS

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = json.loads((ROOT / "src/public/demo_snapshot/index.json").read_text())
CASE = {c["id"]: c["job_id"] for c in SNAP["cases"]}
PATH = "/how-the-pilot-works"


def text(page_html: str) -> str:
    main = re.search(r"<main[^>]*>(.*)</main>", page_html, re.S).group(1)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", main))).replace(" ", " ").strip()


def test_the_page_is_served_and_linked_from_the_navigation_on_every_page():
    c, _ = site()
    r = c.get(PATH)
    assert r.status_code == 200 and "<title>How the 99 GBP pilot works · " in r.text
    assert 'href="/how-the-pilot-works" aria-current="page">How the pilot works</a>' in r.text
    for p in ("/", "/pilot", "/trust", "/privacy", "/terms", "/no-such-page"):
        assert 'href="/how-the-pilot-works"' in c.get(p).text, p


def test_the_page_says_the_plain_steps_and_the_one_price():
    c, _ = site()
    t = text(c.get(PATH).text)
    for must in ("How the 99 GBP pilot works", "It supports your document-checking workflow: it points out what looks missing or out of period, and a person at your firm makes every decision.", "send fictional or anonymised examples",
                 "Never send real client records", "flags documents that are missing or cover the wrong period",
                 "drafts a chase email, built from the checklist, for someone at your firm to review", "A person decides",
                 "Nothing is sent automatically", "introductory price of just 99 GBP", "Sample data",
                 "The demo on this site uses made-up documents and made-up clients"):
        assert must in t, must
    prices = re.findall(r"[£$€]\s?\d[\d,.]*|\d[\d,.]*\s?(?:GBP|USD|EUR|pounds?)\b", t, re.I)
    assert prices and set(prices) == {"99 GBP"}, prices


def test_the_page_never_overclaims_and_uses_no_em_dash():
    c, _ = site()
    raw = c.get(PATH).text
    t = text(raw)
    for never in (r"\bAML\b", r"money laundering", r"guarantee", r"\bcomplian(t|ce)\b", r"accura(te|cy)", r"production-ready", r"\blive\b", r"\blaunch(ed)?\b", r"(?<!never )\bsends? (an )?emails?\b"):
        assert not re.search(never, t, re.I), never
    assert "\u2014" not in raw and "&mdash;" not in raw


def test_the_walkthrough_has_three_numbered_steps_in_order():
    c, _ = site()
    steps = re.findall(r'<li class="walk-step"><h3><span class="walk-num">(Step \d)</span> ([^<]+)</h3>', c.get(PATH).text)
    assert steps == [("Step 1", "Check the checklist"), ("Step 2", "Review what was flagged"), ("Step 3", "Approve a chase email draft, nothing is sent")]


@pytest.mark.parametrize("width", list(WIDTHS))
def test_the_page_is_accessible_and_fits_a_phone(public, browser, width):
    base, _ = public
    ctx, net = guarded(browser, width, bypass=True)                     # bypass ONLY so axe can be injected
    try:
        page = ctx.new_page()
        page.goto(base + PATH); page.wait_for_selector("h1:has-text('pilot works')")
        axe(page, "public-pilot-how", width); no_sideways(page)
        assert page.locator(".walk-num").all_inner_texts() == ["Step 1", "Step 2", "Step 3"]
        assert page.locator("[data-sample-label]").is_visible()
        assert net["blocked"] == []
    finally: ctx.close()


@pytest.mark.parametrize("width", list(WIDTHS))
def test_every_demo_screen_shows_the_sample_data_label(public, browser, width):
    base, _ = public
    ctx, _ = guarded(browser, width)
    try:
        page = ctx.new_page()
        for route in ("#/queue", "#/clients", "#/drafts", "#/history", f"#/job/{CASE['DD-06']}/review", f"#/job/{CASE['DD-01']}/draft"):
            page.goto(base + "/demo" + route); page.wait_for_selector("[data-sample-label]")
            label = page.locator("[data-sample-label]").first
            assert label.is_visible() and label.inner_text().startswith("Sample data"), route
        page.click("text=Make a draft from the checklist")
        source = page.locator("section[aria-label='Checklist source']")
        source.wait_for()
        assert source.locator("[data-sample-label]").inner_text() == "Sample data"
        page.click("[data-verb='approve']"); page.wait_for_selector("text=Approved (done)")
        assert "(SYNTHETIC)" in page.locator("#chain").inner_text(), "the proof chain keeps its synthetic names"
        no_sideways(page)
    finally: ctx.close()
