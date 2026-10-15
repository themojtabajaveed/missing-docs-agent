"""Server-rendered pages of the public DocsDue demo site (M10): landing, pilot request, privacy notice and error pages. Plain HTML, no script,
UK spelling. Every dynamic value is escaped. Every page carries the banner "Synthetic data. Not for real client documents." The claims are
deliberately modest: DocsDue is a demo on a fixed fictional dataset; it is not deployed to any firm, no firm uses it, and it never sends email."""
from html import escape as e

BANNER = "Synthetic data. Not for real client documents."
NOTICE_VERSION = "2026-10-14"
CLOSED = {"switched_off": "Pilot requests are closed at the moment.",
          "operator_not_set": "Pilot requests open once the operator's name and contact address are published in the privacy notice.",
          "no_database": "Pilot requests are closed at the moment: there is nowhere safe to store them yet."}


def layout(title: str, body: str, current: str | None = None) -> str:
    nav = "".join(f'<a href="{href}"{" aria-current=\"page\"" if key == current else ""}>{label}</a>'
                  for key, href, label in (("home", "/", "About"), ("demo", "/demo", "Try the demo"), ("pilot", "/pilot", "Request a pilot"), ("privacy", "/privacy", "Privacy")))
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{e(title)} · DocsDue</title>
<link rel="stylesheet" href="/static/public.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<p class="demo-banner" role="note"><strong>{BANNER}</strong> DocsDue is a demo on a fixed fictional dataset.</p>
<header class="top"><a class="brand" href="/">DocsDue</a><nav aria-label="Main">{nav}</nav></header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="foot"><p>DocsDue is a demo on synthetic data. It is not deployed to any firm, no firm is using it, and it never sends email. Not for real client documents.</p></footer>
</body>
</html>
"""


def landing(built_at: str | None) -> str:
    as_of = f" The demo dataset was fixed on {e(built_at)}." if built_at else ""
    return layout("A review queue for missing client documents", f"""
<section class="hero">
<p class="label">For UK accountancy practices</p>
<h1 class="serif">Know which client documents are still missing, and chase them without the busywork.</h1>
<p class="lede">DocsDue reads the documents a client sends for their VAT return, checks each one against what the period needs, and drafts the chase email for anything still missing. A person approves the exact message. It opens in their own mailbox, and they press Send.</p>
<p class="buttons"><a class="btn primary" href="/demo">Try the demo</a> <a class="btn" href="/pilot">Request a pilot</a></p>
</section>
<section aria-labelledby="how"><h2 id="how">How it works</h2>
<ol class="steps">
<li><strong>Documents in.</strong> The client uploads statements and invoices through a private link.</li>
<li><strong>Checked.</strong> Each document is read, and its dates, names and totals are checked against the document's own words.</li>
<li><strong>Missing items found.</strong> A checklist for the period shows what is complete, what is missing and what needs a person, with the reason.</li>
<li><strong>Chase drafted, approved and sent by you.</strong> The chase is built only from the checklist, never from document text. You approve the exact message; it opens pre-filled in your own Gmail or mail app; you press Send.</li>
</ol></section>
<section class="honest" aria-labelledby="honest"><h2 id="honest">What this is, honestly</h2>
<ul>
<li>This is a <strong>demo on a fixed, fictional dataset</strong> of 20 VAT jobs.{as_of}</li>
<li>It is <strong>not deployed to any firm</strong>, and <strong>no firm is using it</strong>.</li>
<li><strong>The system never sends email.</strong> In the real product a person sends every chase from their own mailbox; in this demo nothing can be sent at all.</li>
<li>In the demo you can look around, but <strong>nothing is saved or sent</strong>, and you cannot change what other visitors see.</li>
<li>It is an early project, not production-ready, and it holds no security certification or compliance accreditation.</li>
</ul></section>
<section aria-labelledby="try"><h2 id="try">Try it</h2>
<p>Open the <a href="/demo">demo</a>: a review queue sorted by what needs a decision first, each client's jobs, the evidence behind each finding, and the chase draft with its approval trail. Then, if it would help your practice, <a href="/pilot">request a pilot</a>.</p></section>
""", "home")


def pilot_form(token: str, closed: str | None = None, errors: dict | None = None, values: dict | None = None, failure: str | None = None) -> str:
    v, errs = values or {}, errors or {}
    if closed:
        return layout("Request a pilot", f"""<h1>Request a pilot</h1>
<p class="flag" role="status">{e(CLOSED.get(closed, CLOSED["switched_off"]))}</p>
<p>Nothing has been collected. You can still <a href="/demo">try the demo</a>.</p>""", "pilot")
    def field(name, label, kind="text", maxlength=100, required=True, autocomplete=None, hint=None):
        err = errs.get(name)
        ids = " ".join(x for x in (f"{name}-hint" if hint else "", f"{name}-error" if err else "") if x)
        attrs = (f' maxlength="{maxlength}"' + (" required" if required else "") + (f' autocomplete="{autocomplete}"' if autocomplete else "")
                 + (f' aria-describedby="{ids}"' if ids else "") + (' aria-invalid="true"' if err else ""))
        ctrl = (f'<textarea id="{name}" name="{name}" rows="5"{attrs}>{e(v.get(name, ""))}</textarea>' if kind == "textarea"
                else f'<input id="{name}" name="{name}" type="{kind}" value="{e(v.get(name, ""))}"{attrs}>')
        return (f'<div class="field"><label for="{name}">{label}{"" if required else " (optional)"}</label>'
                + (f'<p class="hint" id="{name}-hint">{hint}</p>' if hint else "")
                + (f'<p class="error" id="{name}-error">{e(err)}</p>' if err else "") + ctrl + "</div>")
    summary = (f'<div class="flag" role="alert"><p><strong>Please check the form.</strong></p><ul>'
               + "".join(f'<li><a href="#{k}">{e(m)}</a></li>' for k, m in errs.items() if k != "_form") + "</ul></div>") if errs else ""
    fail = f'<p class="flag" role="alert">{e(failure)}</p>' if failure else ""
    consent_err = errs.get("consent")
    return layout("Request a pilot", f"""<h1>Request a pilot</h1>
<p class="lede">Tell us who you are and we will reply by email. Nothing is sent to you automatically, and nothing is shared or sold. Read the <a href="/privacy">privacy notice</a> first.</p>
{fail}{summary}
<form method="post" action="/pilot" class="form" novalidate>
<input type="hidden" name="t" value="{e(token)}">
<div class="hp" aria-hidden="true"><label for="website">Leave this empty</label><input id="website" name="website" type="text" tabindex="-1" autocomplete="off" value=""></div>
{field("name", "Your name", autocomplete="name")}
{field("firm", "Firm", maxlength=150, autocomplete="organization")}
{field("email", "Work email", kind="email", maxlength=254, autocomplete="email", hint="We use it only to reply to this request.")}
{field("message", "Anything we should know", kind="textarea", maxlength=2000, required=False, hint="Up to 2,000 characters. Please do not include client details.")}
<div class="field check"><input id="consent" name="consent" type="checkbox" value="yes" required{' aria-invalid="true" aria-describedby="consent-error"' if consent_err else ""}><label for="consent">I have read the <a href="/privacy">privacy notice</a>.</label>{f'<p class="error" id="consent-error">{e(consent_err)}</p>' if consent_err else ""}</div>
<p><button type="submit" class="primary">Send request</button></p>
</form>""", "pilot")


def pilot_thanks() -> str:
    return layout("Request received", """<h1>Thank you</h1>
<p class="ok" role="status">Your request has been saved. We will reply by email. Nothing has been sent to you automatically.</p>
<p>You can <a href="/demo">go back to the demo</a>.</p>""", "pilot")


def privacy(operator: str | None, contact: str | None, processors: str, retention_days: int) -> str:
    who = e(operator) if operator else "<em>the operator (not yet published: the pilot form stays closed until it is)</em>"
    how = f'<a href="mailto:{e(contact)}">{e(contact)}</a>' if contact else "<em>a contact address (not yet published)</em>"
    months = max(1, round(retention_days / 30.4))
    return layout("Privacy notice", f"""<h1>Privacy notice</h1>
<p class="muted">Version {NOTICE_VERSION}. This notice covers the "Request a pilot" form only. The demo itself collects nothing about you.</p>
<h2>Who we are</h2><p>{who} runs this demo site and decides how the information below is used. Contact: {how}.</p>
<h2>What we collect, and why</h2>
<p>If you send the pilot form: your name, your firm, your work email and anything you write in the message box. We use it only to reply to you about a possible pilot. Our lawful basis is legitimate interests: replying to a request you chose to send.</p>
<p>We do <strong>not</strong> store your IP address. To stop abuse, the site counts requests per address in memory, and forgets an address after an hour without requests. Our web hosting provider may keep its own short-lived access logs, as web hosts do. There are no cookies, no analytics, no tracking and nothing from other websites on these pages.</p>
<h2>Who sees it</h2><p>Only the operator. It is stored by {e(processors)}. We do not sell it or share it with anyone else, and we do not use it for marketing lists.</p>
<h2>How long we keep it</h2><p>Up to {months} months after you send it, then it is deleted. You can ask us to delete it sooner.</p>
<h2>Your rights</h2><p>You can ask to see, correct or delete what we hold about you, or object to our using it, by writing to the contact above. If you are unhappy with how we handle it, you can complain to the Information Commissioner's Office (ico.org.uk).</p>
<h2>The demo</h2><p>The demo shows fictional clients and documents only. Do not upload or type real client details anywhere on this site.</p>""", "privacy")


ERRORS = {404: ("Page not found", "There is nothing at this address."),
          405: ("Not allowed", "This address does not accept that kind of request."),
          413: ("Too large", "That request was too large. Nothing was saved."),
          415: ("Not accepted", "That kind of content is not accepted here. Nothing was saved."),
          429: ("Too many requests", "You are going a little fast. Please wait a moment and try again."),
          500: ("Something went wrong", "That did not work, and nothing was saved. Please try again in a moment."),
          503: ("Down for maintenance", "The demo is closed for a short while. Please try again later.")}


def error_page(status: int, detail: str | None = None) -> str:
    title, text = ERRORS.get(status, ERRORS[500])
    return layout(title, f"""<h1>{e(title)}</h1><p>{e(detail or text)}</p>
<p><a href="/">Go to the start</a> · <a href="/demo">Try the demo</a></p>""")
