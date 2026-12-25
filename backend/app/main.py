"""The calculator's backend: the API under /api, and the built frontend served as static files."""

import json
import os
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import words
from .access import VISITOR_COOKIE
from .api import build_router
from .demo import DemoLimits, RateLimiter, client_of
from .store import Store

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
LOCAL_HOSTS = ("127.0.0.1", "localhost")
MAX_BODY_BYTES = 12_000_000  # a 5 MB wire-list file arrives as about 6.7 MB of base64; the public demo takes less
HSTS = (b"strict-transport-security", b"max-age=31536000")  # the public demo only: it is served over https alone
TOO_MANY = "Too many requests from your address in one minute. Wait a minute and try again."
# The routes the public demo limits per client: the live preview on its own budget (shared with the wire-list grid's
# reading, which follows the same typing), and those that calculate and save, or export, on theirs.
PREVIEW = re.compile(r"^/api/(preview|wire-list)/?$")
LIMITED = re.compile(r"^/api/(runs|results/[^/]+/export/[^/]+)/?$")
HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"content-security-policy", b"frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'"),
]


class GuardMiddleware:
    """Refuses a request body over ``max_bytes``, by its Content-Length and by the bytes that arrive (a chunked body
    has none), and adds the security headers to every response; on the public demo, HSTS too. The body is read in
    full before the app sees it, so a refusal is always a 413, never the framework's "error parsing the body"."""

    def __init__(self, app, max_bytes: int = MAX_BODY_BYTES, demo: bool = False) -> None:
        self.app, self.max_bytes = app, max_bytes
        self.headers = HEADERS + ([HSTS] if demo else [])

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > self.max_bytes):
            return await self.too_large(scope, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] != "http.request":  # the client went away: the app hears it as it would
                first = message
                break
            body += message.get("body", b"")
            if len(body) > self.max_bytes:
                return await self.too_large(scope, send)
            if not message.get("more_body", False):
                first = {"type": "http.request", "body": bytes(body), "more_body": False}
                break
        del body
        pending = [first]

        async def replay():
            return pending.pop() if pending else await receive()

        async def with_headers(message):
            if message["type"] == "http.response.start":
                message["headers"] = list(message.get("headers", [])) + self.headers
            await send(message)

        await self.app(scope, replay, with_headers)

    async def too_large(self, scope, send) -> None:
        megabytes = f"{self.max_bytes / 1_000_000:g}"
        await refuse(scope, send, 413, f"The request is over {megabytes} MB.", self.headers)


class DemoRateMiddleware:
    """The public demo only: per client, at most ``limits.previews_per_minute`` live previews and wire-list readings
    a minute (PREVIEW, which fire after each pause in typing) and ``limits.requests_per_minute`` requests a minute on
    the routes that calculate and save, or export (LIMITED), each on its own budget; past either a 429 in the page's
    language."""

    def __init__(self, app, limits: DemoLimits) -> None:
        self.app = app
        self.previews = RateLimiter(limits.previews_per_minute)
        self.limiter = RateLimiter(limits.requests_per_minute)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            limiter = self.previews if PREVIEW.match(path) else self.limiter if LIMITED.match(path) else None
            if limiter and not limiter.allow(client_of(scope)):
                return await refuse(scope, send, 429, TOO_MANY, [*HEADERS, HSTS, (b"retry-after", b"60")])
        return await self.app(scope, receive, send)


async def refuse(scope, send, status: int, text: str, headers: list) -> None:
    """A refusal written before the app is reached, in the page's language (?lang= or X-Page-Language)."""
    query = dict(p.split("=", 1) for p in scope.get("query_string", b"").decode("latin-1").split("&") if "=" in p)
    lang = words.request_language(query.get("lang"), dict(scope["headers"]).get(b"x-page-language", b"").decode(
        "latin-1"))
    body = json.dumps({"detail": words.say(text, lang)}, ensure_ascii=False).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
                + headers})
    await send({"type": "http.response.body", "body": body})


class VisitorMiddleware:
    """The public demo only: each browser is its own anonymous visitor, by a random id in an HttpOnly, SameSite=Lax,
    Secure cookie, handed to the routes in the request's scope. Secure always, as the demo is served over https: the
    proxy's X-Forwarded-Proto is not relied on. The id is never shown or exported."""

    WELL_FORMED = re.compile(r"[A-Za-z0-9_-]{43}")  # what secrets.token_urlsafe(32) makes

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        visitor = self.from_cookie(dict(scope["headers"]).get(b"cookie", b"").decode("latin-1"))
        fresh = visitor is None
        if fresh:
            visitor = secrets.token_urlsafe(32)
        scope[VISITOR_COOKIE] = visitor

        async def with_cookie(message):
            if fresh and message["type"] == "http.response.start":
                cookie = f"{VISITOR_COOKIE}={visitor}; Path=/; HttpOnly; SameSite=Lax; Secure"
                message["headers"] = list(message.get("headers", [])) + [(b"set-cookie", cookie.encode())]
            await send(message)

        await self.app(scope, receive, with_cookie)

    def from_cookie(self, header: str) -> str | None:
        for part in header.split(";"):
            name, _, value = part.strip().partition("=")
            if name == VISITOR_COOKIE and self.WELL_FORMED.fullmatch(value):
                return value
        return None


def demo_on() -> bool:
    """CALCULATOR_DEMO=1 turns the public demo on; anything else, or nothing, leaves it off."""
    return os.environ.get("CALCULATOR_DEMO") == "1"


def demo_hosts() -> list[str]:
    """CALCULATOR_ALLOWED_HOSTS, comma separated: the names the public demo answers to, besides this machine's own."""
    return [h.strip() for h in os.environ.get("CALCULATOR_ALLOWED_HOSTS", "").split(",") if h.strip()]


def create_app(frontend_dist: Path = FRONTEND_DIST, database_url: str | None = None, demo: bool | None = None,
               allowed_hosts: list[str] | None = None, demo_limits: DemoLimits | None = None) -> FastAPI:
    """The app. demo and allowed_hosts default to CALCULATOR_DEMO and CALCULATOR_ALLOWED_HOSTS; the extra host names
    are answered only on the public demo, and demo_limits (DemoLimits' own values by default) apply only there."""
    demo = demo_on() if demo is None else demo
    limits = (demo_limits or DemoLimits()) if demo else None
    extra_hosts = (demo_hosts() if allowed_hosts is None else allowed_hosts) if demo else []
    # No /docs, /redoc or /openapi.json: nothing in the page calls them (no orphans).
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    def page_language(request: Request) -> str:
        return words.request_language(request.query_params.get("lang"), request.headers.get("x-page-language"))

    @app.exception_handler(StarletteHTTPException)
    async def in_the_page_language(request: Request, exc: StarletteHTTPException):
        """A refusal the app writes, in the language the page asks for with ?lang= or its X-Page-Language header
        (words.py); English as written. A text words.py does not know, such as the framework's own "Not Found",
        stays as written."""
        if isinstance(exc.detail, str):
            exc = StarletteHTTPException(exc.status_code, words.say(exc.detail, page_language(request)), exc.headers)
        return await http_exception_handler(request, exc)

    @app.exception_handler(RequestValidationError)
    async def fields_in_the_page_language(request: Request, exc: RequestValidationError):
        """A value of the wrong shape, named by its field, with the check's message in the page's language."""
        lang = page_language(request)
        if lang != "es":
            return await request_validation_exception_handler(request, exc)
        errors = [e | {"msg": words.field_problem(e, lang)} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": jsonable_encoder(errors)})

    app.include_router(build_router(Store(database_url, demo=demo), limits))

    # Mounted last, so it can't shadow a route. A missing folder stops the server at startup: build the frontend first.
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    if demo:
        app.add_middleware(VisitorMiddleware)
    # Only this machine's own names (and on the public demo, its own address): a web page that points another name at
    # 127.0.0.1 is refused.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[*LOCAL_HOSTS, *extra_hosts])
    app.add_middleware(GuardMiddleware, max_bytes=limits.body_bytes if demo else MAX_BODY_BYTES, demo=demo)
    if demo:  # outermost, so a client past its limit is refused before its body is read
        app.add_middleware(DemoRateMiddleware, limits=limits)
    return app
