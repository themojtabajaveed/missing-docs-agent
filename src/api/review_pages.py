"""The accountant review screen (M9): split-triage queue, evidence review and chase draft with its proof chain. One HTML shell, one script, one
stylesheet and self-hosted fonts (SIL OFL 1.1, licence files beside them), all served from this origin under a strict CSP: no inline script, no
third party, nothing fetched from another origin. Data comes only from the JSON API with the staff member's bearer token (URL fragment, then
sessionStorage). Every string from a document or a client is inserted as text. Nothing here sends a message: an approved chase is handed to the
accountant, who sends it from their own mailbox. The M6 staff screen (/staff) stays as the fallback."""
import pathlib
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response
from brand import fill_html

HERE = pathlib.Path(__file__).resolve().parent / "static" / "review"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob:; font-src 'self'; connect-src 'self'; form-action 'none'; "
       "frame-ancestors 'none'; base-uri 'none'")
ASSETS = {"app.js": "text/javascript", "app.css": "text/css"}
FONT_TYPES = {".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}


def make_router() -> APIRouter:
    r = APIRouter()
    shell = fill_html((HERE / "index.html").read_bytes())          # the product name from brand.PRODUCT_NAME
    files = {n: (HERE / n).read_bytes() for n in ASSETS}
    fonts = {p.name: p.read_bytes() for p in (HERE / "fonts").iterdir() if p.suffix in FONT_TYPES}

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
