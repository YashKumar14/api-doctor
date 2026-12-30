from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from execution import Pool, ready
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from protocol import Item, Message

app = FastAPI(openapi_url=None)
pool = Pool()
SEED = UUID("00000000-0000-4000-8000-000000000001")
runs = {}


class Start(Message):
    revisionId: UUID
    variant: Literal["normal"]


class Run(Start):
    id: UUID
    createdAt: datetime
    elapsedMs: float
    status: int | None
    safeBody: Item | None = None
    verdict: Literal["unchecked", "error"]
    results: list
    error: Literal["transport", "timeout"] | None = None


def problem(status, code):
    return JSONResponse(
        {"code": code, "message": code.replace("_", " "), "requestId": str(uuid4())},
        status,
        headers={"Retry-After": "60"} if status == 429 else None,
    )


@app.middleware("http")
async def local(request: Request, call_next):
    host = request.headers.get("host")
    if host not in ("127.0.0.1:8000", "localhost:8000"):
        return problem(403, "invalid_host")
    if request.method == "POST" and request.headers.get("origin") != f"http://{host}":
        return problem(403, "invalid_origin")
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/v1/seed")
async def seed():
    return {
        "revisionId": SEED,
        "method": "GET",
        "path": "/items/1",
        "enabled": await ready(),
    }


@app.post("/api/v1/runs", status_code=201, response_model_exclude_unset=True)
async def run(request: Request) -> Run:
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        return problem(415, "json_required")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 65536:
            return problem(413, "body_limit")
        data.extend(chunk)
    try:
        job = Start.model_validate_json(data)
    except ValueError:
        return problem(422, "invalid_request")
    if job.revisionId != SEED:
        return problem(404, "unknown_revision")
    if not await ready():
        return problem(503, "isolation_unverified")
    slot = pool.reserve()
    if slot is None:
        return problem(429, "capacity_exceeded")
    started = datetime.now(UTC)
    response = await pool.dispatch(slot)
    result = Run(
        **job.model_dump(),
        id=uuid4(),
        createdAt=started,
        results=[],
        elapsedMs=response.pop("elapsed_us") / 1000,
        **response,
    )
    runs[result.id] = result
    return result


@app.get("/api/v1/runs/{run_id}", response_model_exclude_unset=True)
async def lookup(run_id: str) -> Run:
    try:
        return runs[UUID(run_id)]
    except (ValueError, KeyError):
        return problem(404, "unknown_run")


if Path("dist").is_dir():
    app.mount("/", StaticFiles(directory="dist", html=True))
