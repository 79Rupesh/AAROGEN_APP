import sys
import asyncio

if sys.platform == "win32":
    # Psycopg's async connection implementation requires a selector loop on
    # Windows. Keep this compatibility guard until the driver supports the
    # default ProactorEventLoop used by the supported Python runtime.
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time
import uuid

from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle management for database pooling and startup tasks."""
    setup_logging(log_level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)
    logger.info("Starting %s v%s in %s mode", settings.PROJECT_NAME, settings.VERSION, settings.ENVIRONMENT)
    yield
    logger.info("Shutting down %s gracefully", settings.PROJECT_NAME)


class SafeLoggingMiddleware:
    """Pure ASGI middleware for zero-overhead request ID tracking and safe logging."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()
        status_code = 200

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = list(message.get("headers", []))
                process_time = (time.perf_counter() - start_time) * 1000
                headers.append((b"x-request-id", request_id.encode("latin-1")))
                headers.append((b"x-response-time-ms", f"{process_time:.2f}".encode("latin-1")))
                if scope["path"].startswith(settings.API_V1_PREFIX + "/"):
                    headers = [(k, v) for k, v in headers if k.lower() != b"cache-control"]
                    headers.append((b"cache-control", b"no-store"))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            process_time = (time.perf_counter() - start_time) * 1000
            # Access logs identify the route without patient or document IDs.
            route = getattr(scope.get("route"), "path", None) or "<unmatched>"
            method = scope.get("method", "")
            logger.info("%s %s -> %d (%.2fms)", method, route, status_code, process_time)


def create_application() -> FastAPI:
    """FastAPI application factory with security headers and middleware."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
        redoc_url=f"{settings.API_V1_PREFIX}/redoc",
        lifespan=lifespan
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "Accept", "Authorization"],
        max_age=600,
    )

    # Attach pure ASGI middleware
    app.add_middleware(SafeLoggingMiddleware)

    # Mount versioned API routes
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    secret_paths = {
        f"{settings.API_V1_PREFIX}{path}"
        for path in (
            "/auth/register", "/auth/login", "/auth/refresh",
            "/auth/password-reset/request", "/auth/password-reset/confirm",
            "/patients/otp/request", "/patients/otp/verify", "/patients/register", "/patients/recover",
        )
    }

    @app.exception_handler(RequestValidationError)
    async def sanitize_session_input_error(request: Request, error: RequestValidationError):
        path = request.scope["path"]
        root_path = request.scope.get("root_path", "")
        if request.method != "POST" or not (
            path in secret_paths or path.removeprefix(root_path) in secret_paths
        ):
            return await request_validation_exception_handler(request, error)
        # FastAPI's default validation response can reflect submitted credentials and codes.
        return JSONResponse(
            status_code=422,
            content={"detail": [
                {"loc": issue["loc"], "type": issue["type"], "msg": "Invalid input"}
                for issue in error.errors()
            ]},
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/", tags=["Root"])
    async def root_redirect():
        return {
            "project": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "status": "online",
            "documentation": f"{settings.API_V1_PREFIX}/docs",
            "health": f"{settings.API_V1_PREFIX}/health"
        }

    return app


app = create_application()
