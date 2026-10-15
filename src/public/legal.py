"""The public site's legal pages: privacy notice, terms of use, cookies, refunds and the accessibility statement. DRAFTS: none has been
reviewed by a solicitor, and each page says so until business.LEGAL_REVIEWED is set. They are written from facts only: who runs the site,
where it is hosted and what the code does (docs/milestones/LEGAL_RISK_NOTES.md lists the open questions). Plain HTML, no script, UK spelling,
every dynamic value escaped. Nothing here claims certification, compliance, customers or production readiness, and nothing says the product
sends email.

The business details come from business.py and the product's name from product.NAME, both read at render time."""
from html import escape as e
import product
from . import business, pages


def _status() -> str:
    draft = "" if business.LEGAL_REVIEWED else " <strong>Draft: not yet reviewed by a solicitor.</strong>"
    return f'<p class="muted">Version {e(business.LEGAL_VERSION)}.{draft}</p>'


def _who(operator: str) -> str:
    """'<name>, operated by <operator> (an individual based in <location>; not a registered company)'."""
    return (f"{e(product.NAME)}, operated by {operator}, an individual based in {e(business.LOCATION)}. "
            f"{e(product.NAME)} is not a registered company")


def privacy(operator: str | None, contact: str | None, retention_days: int) -> str:
    """The privacy notice. Its version (business.LEGAL_VERSION) is stored with every pilot request, as the record of what its sender saw."""
    who = _who(e(operator)) if operator else "<em>the operator (not yet published: the pilot form stays closed until it is)</em>"
    how = business.mailto(contact) if contact else "<em>a contact address (not yet published)</em>"
    months = max(1, round(retention_days / 30.4))
    web, web_where = business.WEB_HOST
    db, db_where = business.DATABASE_HOST
    n = e(product.NAME)
    return pages.layout("Privacy notice", f"""<div class="wrap doc page-pad">
<h1>Privacy notice</h1>
{_status()}
<p class="lede">What happens to your details when you use this website, above all when you send the "Request a pilot" form. The demo itself saves nothing about you.</p>
<aside class="in-short" aria-labelledby="short"><h2 id="short">In short</h2><ul>
<li>We collect only what you type into the pilot form: your name, your firm, your work email and a short message.</li>
<li>We use it only to reply to your pilot request, with your agreement, and keep it for up to {months} months.</li>
<li>We do not sell it or share it with anyone else. We set no cookies, and use no analytics and no tracking.</li>
</ul></aside>

<h2>Who we are</h2>
<p>This website is run by {who}. We decide how your details are used: in data protection terms, we are the controller.</p>
<p>Contact: {how}. Write to this address about anything in this notice, including your rights and complaints.</p>

<h2>What we collect, and why</h2>
<p>If you send the pilot form, we collect your name, your firm, your work email and anything you write in the message box, which is optional. We also record when you sent it, and which version of this notice was on the form.</p>
<p>We use these details only to reply to you about a possible pilot of {n}, and for nothing else.</p>
<p><strong>Our lawful basis is your consent</strong>, which you give by ticking the box on the form. You can withdraw it at any time by writing to {how}. We then delete your request and our emails about it. Withdrawing does not make what we did before it unlawful.</p>
<p>You do not have to send the form. We need your name, firm and work email to reply to you; the message is optional. Please do not include anything about your clients.</p>

<h2>When you visit any page</h2>
<p>We do <strong>not</strong> store your IP address. To stop abuse, the site counts the requests from each IP address in its own memory. That count is never written to disk or to the database, and it is lost whenever the site restarts.</p>
<p>Our web host, {e(web)}, passes every request on to the site, and may keep its own short-lived access logs, as web hosts do. For this, and for the count above, we rely on our legitimate interests in keeping the site safe and working. There are no cookies, no analytics, no tracking and nothing from other websites on these pages; the <a href="/cookies">cookies page</a> explains the one check we can make only once the site is live.</p>

<h2>Who sees your details</h2>
<p>Your request is read only by the operator. We do not sell it or share it with anyone else, and we do not add you to any marketing list. We would disclose it only if the law required us to.</p>
<p>Two service providers handle it for us, only on our instructions:</p>
<ul>
<li><strong>{e(db)}</strong>, in {e(db_where)}: stores pilot requests in our database.</li>
<li><strong>{e(web)}</strong>, in {e(web_where)}: runs this website, so every page and form passes through it.</li>
</ul>
<p>We reply to you from a {e(business.EMAIL_PROVIDER)} address, so our emails with you are also held by {e(business.EMAIL_PROVIDER)}, under its own terms.</p>

<h2>Where your details are held</h2>
<ul>
<li>Pilot requests are stored in {e(db_where)}.</li>
<li>The website runs in {e(web_where)}. Germany is in the European Economic Area, which UK law recognises as protecting personal data adequately.</li>
<li>The operator reads and answers pilot requests from {e(business.LOCATION)}, so your details are seen there. The UK has not recognised India as protecting personal data adequately.</li>
<li>{e(business.EMAIL_PROVIDER)} may hold our emails with you outside the UK.</li>
</ul>

<h2>How long we keep it</h2>
<p>Up to {months} months after you send it, and then it is deleted, together with our emails about it. You can ask us to delete it sooner.</p>

<h2>Your rights</h2>
<p>You can ask us, free of charge, to:</p>
<ul>
<li>give you a copy of the details we hold about you;</li>
<li>correct them;</li>
<li>delete them;</li>
<li>restrict how we use them;</li>
<li>give them to you in a common electronic format, to keep or to pass on;</li>
<li>stop using them to keep the site safe, where we rely on legitimate interests (your right to object).</li>
</ul>
<p>You can also withdraw your consent at any time. Write to {how}. We reply within one month.</p>

<h2>Complaints</h2>
<p>If you are unhappy with how we have handled your details, please tell us first, at {how}. We will acknowledge your complaint within 30 days, and tell you what we are doing about it. You also have the right to complain to the Information Commissioner's Office (ICO), the UK's data protection regulator: ico.org.uk.</p>

<h2>Automated decisions</h2>
<p>We make no decision about you by automated means, and we do not profile you.</p>

<h2>If we agree a pilot</h2>
<p>A pilot would involve different information, such as your clients' documents. It would have its own written terms and privacy information, agreed before it starts. This notice does not cover a pilot.</p>

<h2>The demo</h2>
<p>The demo shows fictional clients and documents only, and saves nothing you do in it. Do not upload or type real client details anywhere on this site.</p>

<h2>Changes to this notice</h2>
<p>If we change this notice, its version above changes. Each pilot request records the version its sender saw.</p>
</div>""", "privacy")


def terms() -> str:
    n = e(product.NAME)
    return pages.layout("Terms of use", f"""<div class="wrap doc page-pad">
<h1>Terms of use</h1>
{_status()}
<p class="lede">These terms cover your use of this website and its demo. Please read them with the <a href="/privacy">privacy notice</a>.</p>

<h2>Who we are</h2>
<p>This website is run by {_who(e(business.OPERATOR_NAME))}. Contact: {business.mailto()}.</p>

<h2>What this website is</h2>
<ul>
<li>A demo of {n}, a review queue for UK accountancy practices, running on a fixed, fictional dataset.</li>
<li>It is not deployed to any firm, no firm is using it, and it is not production-ready.</li>
<li>The system never sends email. In the demo, nothing you do is saved or sent.</li>
</ul>

<h2>It is free</h2>
<p>The website, the demo and the pilot request form are free. Nothing is sold here, and we never ask for payment details. See <a href="/refunds">refunds</a>.</p>

<h2>Using the website</h2>
<p>Please:</p>
<ul>
<li>use only the fictional data in the demo, and never type or upload real client details or documents anywhere on this site;</li>
<li>do not try to break or overload the site, get around its security or its limits, or reach parts of it that are not linked;</li>
<li>do not use the site in any way that breaks the law.</li>
</ul>
<p>We may block requests from an address that does any of these things.</p>

<h2>Not professional advice</h2>
<p>Nothing on this site is accounting, tax, legal or other professional advice. The clients, documents, VAT periods and deadlines in the demo are fictional examples.</p>

<h2>Pilot requests</h2>
<p>Sending the pilot form does not create an agreement or a commitment, for you or for us. If we agree a pilot, it will have its own written terms, agreed before it starts.</p>

<h2>Availability and changes</h2>
<p>The site runs on a free hosting plan. It may sleep when nobody is using it and take about a minute to wake up, and it may be unavailable at times. We may change the site, or close it, at any time. We may update these terms; if we do, their version above changes.</p>

<h2>Our responsibility</h2>
<p>We provide the site and the demo free of charge and as they are. We do not promise that they are free of errors or always available. Nothing in these terms limits or excludes any liability that the law does not allow us to limit or exclude, such as liability for death or personal injury caused by negligence, or for fraud.</p>

<h2>Fonts</h2>
<p>The site's fonts, IBM Plex Sans, IBM Plex Mono and Source Serif 4, are used under the SIL Open Font License 1.1. Their licence files are served with them.</p>

<h2>Contact</h2>
<p>{business.mailto()}</p>
</div>""")


def cookies() -> str:
    web, web_where = business.WEB_HOST
    db, db_where = business.DATABASE_HOST
    return pages.layout("Cookies", f"""<div class="wrap doc page-pad">
<h1>Cookies</h1>
{_status()}
<p class="lede">This site sets no cookies, and stores nothing else on your device.</p>

<h2>What we use</h2>
<ul>
<li><strong>No cookies.</strong> No page asks your browser to store a cookie. Our automated tests check every page for this.</li>
<li><strong>No other storage on your device.</strong> No page, the demo included, uses your browser's local storage, session storage or anything like them.</li>
<li><strong>No analytics, tracking or advertising.</strong> We do not measure visitors. There are no social media buttons, embedded videos, maps or adverts.</li>
<li><strong>Nothing from other websites.</strong> The fonts, styles and script all come from this site, so your browser asks no one else for anything.</li>
</ul>

<h2>Your browser's own cache</h2>
<p>As with any website, your browser may keep copies of this site's stylesheets and fonts for up to a day, so pages load faster. They hold nothing about you, and you can clear them in your browser's settings.</p>

<h2>Where the site runs</h2>
<p>The website runs on {e(web)}'s servers in {e(web_where)}. Pilot requests are stored by {e(db)} in {e(db_where)}; your browser never connects to {e(db)}.</p>
<p>One thing we can check only once the site is live: web hosts often put a network service in front of the sites they host, to block attacks. Such a service can set its own short-lived security cookie (Cloudflare's is called <code>__cf_bm</code>) to tell people from automated traffic. If one is set on this site, it is strictly necessary for security, it is not used to track you, and we will list it here.</p>

<h2>Why there is no cookie banner</h2>
<p>A cookie banner asks for your consent to cookies and similar technologies that are not strictly necessary. This site uses none, so there is nothing to ask. If that ever changes, we will update this page first, and ask for your consent wherever the law requires it.</p>

<h2>Contact</h2>
<p>Questions about this page: {business.mailto()}.</p>
</div>""")


def refunds() -> str:
    return pages.layout("Refunds", f"""<div class="wrap doc page-pad">
<h1>Refunds</h1>
{_status()}
<p class="lede">Nothing is for sale here, so there is nothing to refund.</p>
<ul>
<li>The website, the demo and the pilot request form are free.</li>
<li>We take no payments, and we never ask for card or bank details.</li>
</ul>
<p>If we ever offer something for sale, we will publish its price, its terms, and how cancellations and refunds work, including the rights the law gives you, before you can buy it.</p>
<p>Questions: {business.mailto()}.</p>
</div>""")


A11Y_TESTED = "14 October 2026"
A11Y_KNOWN = (    # what the audit found and has not been fixed (docs/compliance/ACCESSIBILITY_AUDIT.md): (where, what, WCAG 2.2 success criterion)
    ("The demo", "Single-key shortcuts (J and K to move, R, D, the digits 0 to 4, / and ?) cannot be switched off.", "2.1.4 Character Key Shortcuts (A)"),
    ("The demo's lists", "Long client names are cut short with “…”, more so with larger letter and word spacing. The full name shows when you select the row.",
     "1.4.12 Text Spacing (AA)"),
    ("The demo", "The two-letter mark at the top of the menu may be read out as its letters rather than as the product's name (not yet checked with a "
     "screen reader).", "4.1.2 Name, Role, Value (A)"),
    ("Maintenance page", "While the site is closed for maintenance, the page shows without its styles, so its links are small.", "2.5.8 Target Size (Minimum) (AA)"),
)


def accessibility() -> str:
    """The accessibility statement: the standard aimed at, how the site was tested and what was not, the known problems, and how to ask for
    help. It claims nothing the audit did not show."""
    known = "".join(f"<li><strong>{e(where)}:</strong> {e(what)} <span class=\"muted\">({e(sc)})</span></li>" for where, what, sc in A11Y_KNOWN)
    return pages.layout("Accessibility", f"""<div class="wrap doc page-pad">
<h1>Accessibility</h1>
{_status()}
<p class="lede">We want everyone to be able to use this site. We aim to meet the Web Content Accessibility Guidelines (WCAG) 2.2 at level AA. The site does not meet all of it yet: the known problems are listed below.</p>

<h2>How we tested</h2>
<p>Last tested on {e(A11Y_TESTED)}, on every public page, every state of the pilot form and the demo's four screens:</p>
<ul>
<li>automated checks with axe-core 4.10.3, using every WCAG 2.0, 2.1 and 2.2 level A and AA rule, in Chromium, at 320, 390 and 1280 pixels wide;</li>
<li>a keyboard walk of each page, checking that every stop has a visible focus outline and that nothing covers it;</li>
<li>the size and spacing of every link and button, text spacing increased as WCAG describes, and the layout at 320 pixels wide without sideways scrolling.</li>
</ul>
<p>Automated checks cannot find every problem.</p>

<h2>What we have not tested yet</h2>
<ul>
<li>No one has tested the site with a screen reader, such as VoiceOver, NVDA or JAWS, or with voice control.</li>
<li>We have tested only in Chromium, not in Safari or Firefox, and not on real phones or tablets.</li>
</ul>

<h2>Known problems</h2>
<ul>
{known}
</ul>
<p>The public pages themselves (the home page, the pilot form, and the privacy, terms, cookies, refunds and accessibility pages) passed every check above.</p>

<h2>Tell us about a problem</h2>
<p>If something on this site does not work for you, or you need its content in another format, email {business.mailto()}. Tell us the page and what went wrong. We will reply, and do what we reasonably can to help.</p>
</div>""")
