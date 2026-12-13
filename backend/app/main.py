import os
import secrets
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from threading import Lock
from time import monotonic

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from backend.app.config import ROOT, settings
from backend.app.core.logging import configure_logging, request_logging
from backend.app.database import SessionLocal, engine
from backend.app.models.entities import AgentRun
from backend.app.routes.api import router


@asynccontextmanager
async def lifespan(app):
    if settings.app_env == "production" and not settings.app_access_token:
        raise RuntimeError("Production requires APP_ACCESS_TOKEN")
    if os.getenv("RENDER") == "true" and not settings.resolved_database_url.startswith(
        "postgresql"
    ):
        raise RuntimeError(
            "Render requires a persistent PostgreSQL DATABASE_URL; SQLite files on free services are ephemeral."
        )
    configure_logging()
    with SessionLocal() as db:
        for run in db.scalars(select(AgentRun).where(AgentRun.status.in_(["queued", "running"]))):
            run.status = "failed"
            run.state = {**run.state, "errors": ["Backend restarted; submit the workflow again."]}
        db.commit()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)
app.middleware("http")(request_logging)


_requests = defaultdict(deque)
_request_lock = Lock()


@app.middleware("http")
async def protect_api(request: Request, call_next):
    if (
        request.url.path.startswith("/api/v1")
        and request.url.path != "/api/v1/health"
        and request.method != "OPTIONS"
        and settings.app_access_token
    ):
        if not secrets.compare_digest(
            request.headers.get("authorization", ""), "Bearer " + settings.app_access_token
        ):
            return JSONResponse(status_code=401, content={"detail": "Valid access token required"})
    if (
        settings.app_env == "production"
        and request.url.path.startswith("/api/v1")
        and request.url.path != "/api/v1/health"
        and request.method != "OPTIONS"
    ):
        now = monotonic()
        client = request.client.host if request.client else "unknown"
        with _request_lock:
            # Periodically remove inactive buckets; the limiter is per-process.
            for key in list(_requests):
                if not _requests[key] or _requests[key][-1] < now - 60:
                    del _requests[key]
            bucket = _requests[client]
            while bucket and bucket[0] < now - 60:
                bucket.popleft()
            if len(bucket) >= 240:
                return JSONResponse(
                    status_code=429, content={"detail": "Rate limit exceeded; retry in one minute."}
                )
            bucket.append(now)
    if request.method in ["POST", "PUT"]:
        length = request.headers.get("content-length")
        if length and (not length.isdigit() or int(length) > 6 * 1024 * 1024):
            return JSONResponse(status_code=413, content={"detail": "Request exceeds size limit."})
    return await call_next(request)


@app.exception_handler(ValueError)
async def invalid_value(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)[:200]})


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse(
        status_code=409,
        content={"detail": "Record conflicts with existing data or database constraints."},
    )


@app.exception_handler(Exception)
async def safe_error(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Operation failed safely. Check local service configuration."},
    )


@app.get("/api/v1/health")
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "app": settings.app_name}


app.include_router(router)


class FrontendFiles(StaticFiles):
    """Serve the built React app with SPA navigation and real API/asset 404s."""

    async def get_response(self, path, scope):
        path = path.replace("\\", "/").lstrip("/")
        if path == "api" or path.startswith("api/"):
            raise StarletteHTTPException(404)
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            headers = dict(scope.get("headers", []))
            if error.status_code == 404 and b"text/html" in headers.get(b"accept", b""):
                # Only application routes, never missing compiled assets, use the SPA.
                if path == "assets" or path.startswith("assets/") or "." in path.rsplit("/", 1)[-1]:
                    raise
                return await super().get_response("index.html", scope)
            raise


if settings.serve_frontend:
    app.mount("/", FrontendFiles(directory=ROOT / "frontend/dist", html=True), name="frontend")
