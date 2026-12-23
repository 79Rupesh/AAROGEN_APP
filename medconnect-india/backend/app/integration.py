"""TEST ONLY. Single origin for the private, disposable laboratory acceptance stack."""
from contextlib import asynccontextmanager
import os
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.api.v1.health import router as health
from app.api.v1 import admin as admin_api, billing, finance as finance_api
from app.branch_sandbox.app import _verify_runtime, create_branch_sandbox_app
from app.phr.app import create_phr_app
from app.main import SafeLoggingMiddleware


def create_app(*, test_vault=None):
    if (settings.ENVIRONMENT != "testing" or settings.AAROGEN_INTEGRATION != "TEST_ONLY"
            or settings.MIGRATION_DATABASE_URL or settings.DEBUG or settings.SMS_PROVIDER != "mock"):
        raise RuntimeError("Isolated integration settings required")
    keys = [os.environ.get(k, "") for k in ("G2_TEST_SOURCE_KEY", "G2_TEST_ACK_KEY")]
    if len(set(keys)) != 2 or any(len(k) != 64 or len(bytes.fromhex(k)) != 32 for k in keys):
        raise RuntimeError("Separate ephemeral gateway keys required")
    from app.booking.app import create_app as booking

    @asynccontextmanager
    async def startup(app):
        async with AsyncSessionLocal() as session:
            await _verify_runtime(session)
            if not await session.scalar(text("""SELECT version_num='0037_clinical_acceptance'
                AND to_regclass('phr_sandbox.medical_records') IS NOT NULL
                AND to_regclass('mobile_notice.inbox') IS NOT NULL
                AND to_regclass('gateway_test.machine') IS NOT NULL
                AND to_regclass('gateway_test.key_history') IS NOT NULL
                AND to_regclass('booking_sandbox.safety_review') IS NOT NULL
                AND to_regclass('booking_sandbox.observation_history') IS NOT NULL
                AND to_regprocedure('booking_sandbox.pending_safety(uuid,uuid)') IS NOT NULL
                AND to_regclass('public.finance_payment_orders') IS NOT NULL
                AND to_regclass('public.finance_reconciliation_exceptions') IS NOT NULL
                AND to_regclass('public.provider_callback_nonces') IS NOT NULL
                AND to_regclass('public.admin_audit_logs') IS NOT NULL
                AND to_regclass('public.admin_branch_verifications') IS NOT NULL FROM alembic_version""")):
                raise RuntimeError("Incomplete integration migration")
        yield

    root = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=startup)
    root.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)
    root.add_middleware(SafeLoggingMiddleware)
    root.include_router(health, prefix="/api/v1")
    # Match only explicit namespaces. Auth, consent and release have one owner.
    booking_app = booking()
    # Only these authenticated read contracts are shared with the patient web
    # client. Preserve the original dependencies, response filters and validators.
    from app.api.v1 import consent, laboratories, patients

    for prefix, source, allowed in (
        ("/patients", patients.router, {"/me/profile", "/me/test-orders"}),
        ("/consent", consent.router, {"/me", "/me/history"}),
        ("/laboratories", laboratories.router, {""}),
    ):
        reads = [
            route for route in source.routes
            if isinstance(route, APIRoute) and route.methods == {"GET"} and route.path in allowed
        ]
        if len(reads) != len(allowed) or {r.path for r in reads} != allowed:
            raise RuntimeError("Unexpected patient read contract")
        booking_app.include_router(APIRouter(routes=reads), prefix="/api/v1" + prefix)
    booking_app.get("/api/v1/patients/me/bills")(billing.my_bills)
    booking_app.include_router(finance_api.router, prefix="/api/v1/finance", tags=["Finance & Reconciliation"])
    booking_app.include_router(admin_api.router, prefix="/api/v1/admin", tags=["Platform Administration"])
    services = {
        "sandbox": create_branch_sandbox_app(AsyncSessionLocal),
        "phr": create_phr_app(AsyncSessionLocal, vault=test_vault),
        "api": booking_app,
    }
    root.state.owners = services

    @root.middleware("http")
    async def allowed_paths(request, next_handler):
        path = request.scope["path"]
        if not path.startswith(("/api/v1/", "/sandbox/laboratories/", "/phr/patients/")):
            return JSONResponse({"detail": "Unavailable"}, 404, headers={"Cache-Control":"no-store"})
        response = await next_handler(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    # Each service retains its original full route paths and own DB dependencies.
    async def dispatch(scope, receive, send):
        namespace = scope["path"].split("/", 2)[1]
        await services[namespace](scope, receive, send)

    root.mount("/", dispatch)
    return root
