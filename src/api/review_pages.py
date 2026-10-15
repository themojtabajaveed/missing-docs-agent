"""The accountant review screen (M9): split-triage queue, evidence review and chase draft with its proof chain. One HTML shell, the screen's script
and stylesheet, the interaction layer's (keys.js and keys.css: shortcuts that can be switched off or remapped, WCAG 2.1.4; palette.js: Ctrl K;
states.js and states.css: offline, sign-in ended, a screen that did not load, empty lists and every screen's edge cases; phone.css: the tab bar
along the bottom of a phone; print.css: the message and its proof chain on paper) and self-hosted fonts (SIL OFL 1.1, licence files beside them), all served from this origin under a strict CSP: no
inline script, no third party, nothing fetched from another origin. Data comes only from the JSON API with the staff member's bearer token (URL
fragment, then sessionStorage). Every string from a document or a client is inserted as text. Nothing here sends a message: an approved chase is
handed to the accountant, who sends it from their own mailbox. The M6 staff screen (/staff) stays as the fallback."""
import pathlib
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response

HERE = pathlib.Path(__file__).resolve().parent / "static" / "review"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; form-action 'none'; "
       "frame-ancestors 'none'; base-uri 'none'")
ASSETS = {"app.js": "text/javascript", "app.css": "text/css", "keys.js": "text/javascript", "keys.css": "text/css", "palette.js": "text/javascript",
          "states.js": "text/javascript", "states.css": "text/css", "phone.css": "text/css", "print.css": "text/css"}
FONT_TYPES = {".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}


def make_router(serve_shell: bool = True) -> APIRouter:
    """serve_shell=False: only the script, stylesheet and fonts (the public demo site serves its own shell, see public.app)."""
    r = APIRouter()
    shell = (HERE / "index.html").read_bytes()
    files = {n: (HERE / n).read_bytes() for n in ASSETS}
    fonts = {p.name: p.read_bytes() for p in (HERE / "fonts").iterdir() if p.suffix in FONT_TYPES}

    if serve_shell:
        @r.get("/review")
        def review(): return HTMLResponse(shell, headers={"Content-Security-Policy": CSP, "X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store",
                                                           "Referrer-Policy": "no-referrer"})

    @r.get("/review/static/{name}")
    def asset(name: str):
        if name not in files: return Response(status_code=404)
        return Response(files[name], media_type=ASSETS[name], headers={"Content-Security-Policy": "default-src 'none'", "Cache-Control": "no-store"})

    @r.get("/review/static/fonts/{name}")
    def font(name: str):
        if name not in fonts: return Response(status_code=404)
        return Response(fonts[name], media_type=FONT_TYPES[pathlib.Path(name).suffix],
                        headers={"Content-Security-Policy": "default-src 'none'", "Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})

    return r
