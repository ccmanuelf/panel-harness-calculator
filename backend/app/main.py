"""The calculator's backend: the API under /api, and the built frontend served as static files."""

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
from .api import build_router
from .store import Store

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
LOCAL_HOSTS = ("127.0.0.1", "localhost")
MAX_BODY_BYTES = 12_000_000  # a 5 MB wire-list file arrives as about 6.7 MB of base64
HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"content-security-policy", b"frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'"),
]


class GuardMiddleware:
    """Refuses a request body over MAX_BODY_BYTES and adds the security headers to every response."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > MAX_BODY_BYTES):
            return await _too_large(send)
        received = 0
        started = False

        async def counted_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > MAX_BODY_BYTES:
                    raise _BodyTooLarge
            return message

        async def with_headers(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                message["headers"] = list(message.get("headers", [])) + HEADERS
            await send(message)

        try:
            await self.app(scope, counted_receive, with_headers)
        except _BodyTooLarge:
            if not started:
                await _too_large(send)


class _BodyTooLarge(Exception):
    pass


async def _too_large(send) -> None:
    body = b'{"detail":"The request is over 12 MB."}'
    await send({"type": "http.response.start", "status": 413,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
                + HEADERS})
    await send({"type": "http.response.body", "body": body})


def create_app(frontend_dist: Path = FRONTEND_DIST, database_url: str | None = None) -> FastAPI:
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

    app.include_router(build_router(Store(database_url)))

    # Mounted last, so it can't shadow a route. A missing folder stops the server at startup: build the frontend first.
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    # Only this machine's own names: a web page that points another name at 127.0.0.1 is refused.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(LOCAL_HOSTS))
    app.add_middleware(GuardMiddleware)
    return app
