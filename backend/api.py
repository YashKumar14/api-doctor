"""Loopback-only HTTP boundary. No unsigned or memory-only application mode."""

import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic_ns
from uuid import uuid4

from auth import admin, domain, routes
from auth.security import Fault, Security, load_key
from auth.sessions import Accounts
from correlation import current_id, request_id
from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from settings import WINDOW_SECONDS
from starlette.exceptions import HTTPException
from storage.access import Conflict, Denied, Missing
from storage.database import Database, StorageFailure
from storage.services import HistoryUnconfirmed


def problem(status: int, code: str) -> JSONResponse:
    headers = {"Cache-Control": "no-store"}
    if status == 429:
        headers["Retry-After"] = str(WINDOW_SECONDS)
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(
        {"code": code, "message": code.replace("_", " "), "requestId": str(request_id())},
        status,
        headers=headers,
    )


async def boundary(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    identifier = uuid4()
    token = current_id.set(identifier)
    started = monotonic_ns()
    try:
        try:
            response = await dispatch(request, call_next)
        except (RuntimeError, OSError, ResponseValidationError):
            # Exception text and tracebacks may contain credentials or SQL parameters.
            response = problem(500, "internal_error")
        response.headers["X-Request-ID"] = str(identifier)
        secure_headers(response)
        status = response.status_code
        logging.getLogger("uvicorn.error").log(
            logging.ERROR if status >= 500 else logging.INFO,
            json.dumps({
                "event": "http.response",
                "requestId": str(identifier),
                "status": status,
                "durationMs": (monotonic_ns() - started) // 1_000_000,
            }),
        )
        return response
    finally:
        current_id.reset(token)


async def dispatch(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    host = request.headers.get("host")
    if len(request.headers.getlist("host")) != 1 or host not in ("127.0.0.1:8000", "localhost:8000"):
        return problem(403, "invalid_host")
    if len(request.headers.getlist("authorization")) > 1:
        return problem(401, "authentication_required")
    if request.method not in ("GET", "HEAD"):
        if request.headers.getlist("origin") != [f"http://{host}"]:
            return problem(403, "invalid_origin")
        spec = request.url.path.endswith("/specs") and request.method == "POST"
        media = request.headers.get("content-type", "").split(";")[0]
        if media != "application/json" and not (spec and media == "application/yaml"):
            return problem(415, "json_required")
        # Require a bounded body before the framework parses credentials.
        size = request.headers.get("content-length", "0")
        if (
            request.headers.get("transfer-encoding")
            or not size.isdecimal()
            or not size.isascii()
            or len(size) > 7
            or int(size) > (1048576 if spec else 65536)
        ):
            return problem(413, "body_limit")
    return await call_next(request)


def secure_headers(response: Response) -> None:
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            "Referrer-Policy": "no-referrer",
        }
    )


async def errors(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, HTTPException):
        codes = {404: "not_found", 405: "method_not_allowed"}
        response = problem(exc.status_code, codes.get(exc.status_code, "http_error"))
        if exc.headers and "Allow" in exc.headers:
            response.headers["Allow"] = exc.headers["Allow"]
        return response
    if isinstance(exc, Fault):
        return problem(exc.status, exc.code)
    if isinstance(exc, HistoryUnconfirmed):
        return problem(503, "execution_history_unconfirmed")
    if isinstance(exc, StorageFailure):
        return problem(503, "storage_unavailable")
    if isinstance(exc, Denied):
        return problem(403, "forbidden")
    if isinstance(exc, Missing):
        return problem(404, "not_found")
    if isinstance(exc, Conflict):
        return problem(409, "conflict")
    return problem(422, "invalid_request")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    security = Security(load_key())
    db = Database()
    app.state.accounts = Accounts(db, security)
    try:
        yield
    finally:
        await db.close()


def create_app() -> FastAPI:
    app = FastAPI(openapi_url=None, lifespan=lifespan, redirect_slashes=False)
    app.middleware("http")(boundary)
    for kind in (
        Fault,
        StorageFailure,
        Denied,
        Missing,
        Conflict,
        HTTPException,
        RequestValidationError,
        ValueError,
    ):
        app.add_exception_handler(kind, errors)
    router = APIRouter(prefix="/api/v1")

    @router.get("/health")
    async def health() -> dict[str, bool]:
        return {"ok": True}

    router.include_router(routes.router)
    router.include_router(admin.router)
    router.include_router(domain.router)
    app.include_router(router)
    if Path("dist").is_dir():
        app.mount("/", StaticFiles(directory="dist", html=True))
    return app


app = create_app()
