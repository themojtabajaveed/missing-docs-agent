"""The review screen on paper or as a PDF (UX_PLAN.md P2.2 print styles, UX_10_OF_10 M6 and its Print / PDF row), in a real browser (Playwright
Chromium) against the public demo under uvicorn.

The draft page is printed with page.pdf() and the PDF's own text is read back (pypdf): the demo label, the message, the four proof-chain steps
and the full fingerprint are on paper; the rail, buttons and key hints are not. Every screen is also checked under print media: no rail,
filters, lanes, buttons, forms or key hints; black on white; one column as wide as the paper; the whole queue, not a scrolling box; no
proof-chain step split across pages. On a screen print.css changes nothing. Run: pytest tests/test_print_ui_browser.py."""
import io, json, os, pathlib, re
import pytest
from pypdf import PdfReader
from test_staff_ui_browser import browser                                          # noqa: F401 (fixture)
from test_public_ui_browser import public, SNAP                                    # noqa: F401 (fixture)

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = SNAP["responses"]
QUEUE = R[f"/v1/tenants/{SNAP['tenant_id']}/queue"]["json"]["items"]
JOB = next(x["id"] for x in QUEUE if x["exception"]["code"] == "waiting_on_client")     # approved, opened in Gmail and reported sent: all four steps
DRAFT = next(v["json"]["items"][0] for k, v in R.items() if k.endswith(f"/jobs/{JOB}/drafts"))
CHAIN = next(v["json"] for k, v in R.items() if k.endswith(f"/drafts/{DRAFT['id']}/proof-chain"))
SHA = CHAIN["steps"][1]["message_sha256"]
WRONG_PERIOD = next(x["id"] for x in QUEUE if x["exception"]["code"] == "wrong_period")
SCREENS = (("/demo#/queue", "ol#rows li[data-job]"), ("/demo#/clients", "#client-rows li[data-client]"), (f"/demo#/job/{WRONG_PERIOD}/review", "section[aria-label='Finding']"),
           (f"/demo#/job/{JOB}/draft", "#chain .steps"), ("/demo#/drafts", "table.simple"), ("/demo#/history", "main h1"))
PAPER = {"width": 794, "height": 1123}                                             # A4 at 96 px to the inch
PRINTED = r"""() => {
  const shown = (e) => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== "hidden";
  const screenOnly = [...document.querySelectorAll('.rail, .filters, .lanes, .crumb, [data-keys-hint], .toast, .states p, .buttons, form, button:not(.rowbtn), .btn, input, select, textarea')].filter(shown);
  const text = [...document.querySelectorAll('body *')].filter(e => shown(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
  const notBlack = text.filter(e => getComputedStyle(e).color !== "rgb(0, 0, 0)").map(e => e.tagName + "." + e.className);
  const notWhite = [...document.querySelectorAll('body, body *')].filter(e => shown(e) && !["rgba(0, 0, 0, 0)", "rgb(255, 255, 255)", "rgb(0, 0, 0)"].includes(getComputedStyle(e).backgroundColor)).map(e => e.tagName + "." + e.className);
  const banner = document.querySelector('.demo-banner');
  return { screenOnly: screenOnly.map(e => e.tagName + "." + e.className + " " + (e.innerText || "").trim().slice(0, 30)), notBlack: notBlack.slice(0, 5), notWhite: notWhite.slice(0, 5),
           banner: banner && shown(banner) ? banner.innerText : null, main: Math.round(document.querySelector('main').getBoundingClientRect().width), vw: innerWidth,
           steps: [...document.querySelectorAll('.steps li')].map(li => getComputedStyle(li).breakInside) };
}"""


def printed(page):
    page.emulate_media(media="print")
    try: return page.evaluate(PRINTED)
    finally: page.emulate_media(media="screen")


def test_the_draft_prints_its_message_and_proof_chain_with_the_full_fingerprint(public, browser):
    base, _ = public
    ctx = browser.new_context(viewport=PAPER)
    try:
        page = ctx.new_page(); page.goto(base + f"/demo#/job/{JOB}/draft"); page.wait_for_selector("#chain .steps")
        pdf = page.pdf(format="A4", print_background=False)
        if os.environ.get("MDA_BROWSER_OUT"): pathlib.Path(os.environ["MDA_BROWSER_OUT"], "print-draft.pdf").write_bytes(pdf)
        reader = PdfReader(io.BytesIO(pdf))
        text = "\n".join(p.extract_text() for p in reader.pages)
        flat = re.sub(r"\s+", "", text)
        assert "Synthetic data. Not for real client documents." in text and "nothing is saved or sent" in text, "the demo label is kept on paper"
        assert SHA in flat, "the fingerprint is printed in full"
        assert re.sub(r"\s+", "", DRAFT["subject"]) in flat and "Proof chain" in text and "Opening Gmail is not proof of sending." in text
        for step in ("Draft (done)", "Approved (done)", "Opened in Gmail (done)", "Reported sent (done)"): assert step in text, step
        for gone in ("Shortcuts", "Edit (requires reapproval)", "Copy text", "Open in mail app", "Did you send it?", "← Queue", "Opens a pre-filled draft"):
            assert gone not in text, f"{gone!r} is on paper"
        assert not re.search(r"^Or:", text, re.M), "a line of hidden buttons leaves nothing behind"
        assert len(reader.pages) <= 3, f"{len(reader.pages)} pages"
        p = printed(page)
        assert p["steps"] == ["avoid"] * 4, "no proof-chain step is split across two pages"
    finally: ctx.close()


@pytest.mark.parametrize("path,ready", SCREENS, ids=["queue", "clients", "evidence", "draft", "drafts", "history"])
def test_every_screen_prints_black_on_white_without_what_only_works_on_a_screen(public, browser, path, ready):
    base, _ = public
    ctx = browser.new_context(viewport=PAPER)
    try:
        page = ctx.new_page(); page.goto(base + path); page.wait_for_selector(ready)
        p = printed(page)
        assert not p["screenOnly"], f"on paper: {p['screenOnly']}"
        assert not p["notBlack"] and not p["notWhite"], f"not black on white: {p['notBlack']} {p['notWhite']}"
        assert p["banner"] and "Synthetic data" in p["banner"], "the demo label is kept"
        assert p["main"] >= p["vw"] - 40, "one column as wide as the paper (the rail's column is gone)"
        assert page.evaluate("getComputedStyle(document.querySelector('.rail')).display") != "none", "the screen itself is unchanged"
    finally: ctx.close()


def test_the_queue_prints_every_job_not_a_scrolling_box(public, browser):
    base, _ = public
    ctx = browser.new_context(viewport=PAPER)
    try:
        page = ctx.new_page(); page.goto(base + "/demo"); page.wait_for_selector("ol#rows li[data-job]")
        page.emulate_media(media="print")
        rows = page.evaluate("(() => { const ol = document.getElementById('rows'); return { n: ol.querySelectorAll('li[data-job]').length, cut: ol.scrollHeight > ol.clientHeight + 1, "
                             "names: [...ol.querySelectorAll('.rowbtn .name')].filter(e => e.scrollWidth > e.clientWidth + 1).length }; })()")
        assert rows["n"] == len(QUEUE) and not rows["cut"], rows
        assert rows["names"] == 0, "names wrap on paper instead of being cut with an ellipsis"
    finally: ctx.close()


def test_print_css_applies_only_to_print_and_is_linked_from_the_shell():
    css = re.sub(r"/\*.*?\*/", "", (ROOT / "src/api/static/review/print.css").read_text(), flags=re.S).strip()
    assert css.startswith("@media print {") and css.endswith("}"), "every rule is inside @media print"
    depth, start = 0, css.index("{")
    for i, ch in enumerate(css[start:], start):
        depth += ch == "{"; depth -= ch == "}"
        assert depth > 0 or i == len(css) - 1, "nothing outside the one @media print block"
    assert "url(" not in css and "@import" not in css
    html = (ROOT / "src/api/static/review/index.html").read_text()
    sheets = re.findall(r'<link rel="stylesheet" href="/review/static/([a-z]+\.css)">', html)
    assert sheets[-1] == "print.css", f"print.css comes last, so it wins over the screen's rules: {sheets}"
    from api import review_pages
    assert review_pages.ASSETS.get("print.css") == "text/css"
