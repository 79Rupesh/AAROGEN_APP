from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.database import check_db_health
from app.core.rate_limit import check_redis_health


router = APIRouter()


class HealthCheckResponse(BaseModel):
    status: str = Field(description="Operational status: healthy or degraded")
    project: str
    version: str
    environment: str
    database_connected: bool
    timestamp: datetime


class ReadinessCheckResponse(BaseModel):
    status: str = Field(description="Readiness status: ready or degraded")
    project: str
    version: str
    environment: str
    database_connected: bool
    redis_configured: bool
    redis_connected: bool | None = None
    timestamp: datetime


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK,
    responses={503: {"model": HealthCheckResponse, "description": "Database is unavailable"}},
    summary="Service Health & Connectivity Probe",
    description="Returns service uptime, deployment version, and live database connectivity status."
)
async def get_health_status(response: Response) -> HealthCheckResponse:
    db_ok = await check_db_health()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    overall_status = "healthy" if db_ok else "degraded"
    
    return HealthCheckResponse(
        status=overall_status,
        project=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        database_connected=db_ok,
        timestamp=datetime.now(timezone.utc)
    )


@router.get(
    "/ready",
    response_model=ReadinessCheckResponse,
    status_code=status.HTTP_200_OK,
    responses={503: {"model": ReadinessCheckResponse, "description": "Required dependencies are unavailable"}},
    summary="Service Readiness Probe",
    description="Verifies live PostgreSQL and configured Redis dependency readiness without exposing secrets."
)
async def get_readiness_status(response: Response) -> ReadinessCheckResponse:
    db_ok = await check_db_health()
    redis_url = getattr(settings, "REDIS_URL", "").strip()
    redis_configured = bool(redis_url)
    redis_ok: bool | None = None
    if redis_configured:
        try:
            redis_ok = await check_redis_health(redis_url)
        except Exception:
            redis_ok = False

    ready = db_ok and (redis_ok is True if redis_configured else True)
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessCheckResponse(
        status="ready" if ready else "degraded",
        project=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        database_connected=db_ok,
        redis_configured=redis_configured,
        redis_connected=redis_ok,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    status_code=status.HTTP_200_OK,
    summary="Operational Prometheus Metrics (Private)",
    description="Privacy-preserving operational counters restricted to loopback/internal or testing scrape.",
)
async def get_metrics(request: Request) -> PlainTextResponse:
    from app.main import get_operational_metrics
    from app.services.provider_contracts import provider_metrics

    peer = request.client.host if request.client else ""
    xff = (request.headers.get("x-forwarded-for") or "").strip()
    xri = (request.headers.get("x-real-ip") or "").strip()
    forwarded = (request.headers.get("forwarded") or "").strip()
    has_non_loopback_proxy = any(
        val and val not in {"127.0.0.1", "::1"}
        for val in (xff, xri, forwarded)
    )
    if settings.ENVIRONMENT != "testing" and (peer not in {"127.0.0.1", "::1"} or has_non_loopback_proxy):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Metrics endpoint is private")

    db_ok = await check_db_health()
    redis_url = getattr(settings, "REDIS_URL", "").strip()
    redis_up = 0
    if redis_url:
        try:
            redis_up = 1 if await check_redis_health(redis_url) else 0
        except Exception:
            redis_up = 0
    counters = get_operational_metrics()
    p_snap = provider_metrics.snapshot()
    scanner_mode = getattr(settings, "MALWARE_SCANNER_PROVIDER", "disabled")
    scanner_up = 1 if (
        (scanner_mode == "clamav" and bool(getattr(settings, "CLAMAV_SOCKET_PATH", "")))
        or (scanner_mode == "cloud_verdict" and getattr(settings, "CLOUD_SCANNER_ENDPOINT", "").startswith("https://"))
    ) else 0
    lines = [
        "# HELP aarogen_http_requests_total Total HTTP requests handled",
        "# TYPE aarogen_http_requests_total counter",
        f"aarogen_http_requests_total {int(counters['http_requests_total'])}",
        "# HELP aarogen_http_5xx_total Total HTTP 5xx responses",
        "# TYPE aarogen_http_5xx_total counter",
        f"aarogen_http_5xx_total {int(counters['http_5xx_total'])}",
        "# HELP aarogen_http_latency_ms_sum Cumulative HTTP request latency in milliseconds",
        "# TYPE aarogen_http_latency_ms_sum counter",
        f"aarogen_http_latency_ms_sum {float(counters['http_latency_ms_sum']):.2f}",
        "# HELP aarogen_database_up PostgreSQL connectivity (1=up, 0=down)",
        "# TYPE aarogen_database_up gauge",
        f"aarogen_database_up {1 if db_ok else 0}",
        "# HELP aarogen_redis_up Redis connectivity (1=up, 0=down/unconfigured)",
        "# TYPE aarogen_redis_up gauge",
        f"aarogen_redis_up {redis_up}",
        "# HELP aarogen_scanner_available Malware scanner configured availability (1=configured, 0=unavailable)",
        "# TYPE aarogen_scanner_available gauge",
        f"aarogen_scanner_available {scanner_up}",
        "# HELP aarogen_callback_rejections_total Total rejected provider callbacks",
        "# TYPE aarogen_callback_rejections_total counter",
        f"aarogen_callback_rejections_total {int(p_snap['callback_rejections'])}",
        "# HELP aarogen_delivery_failures_total Total notification delivery failures",
        "# TYPE aarogen_delivery_failures_total counter",
        f"aarogen_delivery_failures_total {int(p_snap['delivery_failures'])}",
        "# HELP aarogen_storage_failures_total Total storage/KMS operation failures",
        "# TYPE aarogen_storage_failures_total counter",
        f"aarogen_storage_failures_total {int(p_snap['storage_failures'])}",
        "# HELP aarogen_provider_requests_total Total provider requests by category",
        "# TYPE aarogen_provider_requests_total counter",
    ]
    for cat in ("fcm", "sms_otp", "smtp", "object_storage", "kms", "malware_scanning"):
        lines.append(f'aarogen_provider_requests_total{{category="{cat}"}} {int(p_snap["requests"].get(cat, 0))}')
    lines.append("# HELP aarogen_provider_errors_total Total provider errors by category")
    lines.append("# TYPE aarogen_provider_errors_total counter")
    for cat in ("fcm", "sms_otp", "smtp", "object_storage", "kms", "malware_scanning"):
        lines.append(f'aarogen_provider_errors_total{{category="{cat}"}} {int(p_snap["errors"].get(cat, 0))}')
    lines.append("# HELP aarogen_provider_retries_total Total provider retries by category")
    lines.append("# TYPE aarogen_provider_retries_total counter")
    for cat in ("fcm", "sms_otp", "smtp", "object_storage", "kms", "malware_scanning"):
        lines.append(f'aarogen_provider_retries_total{{category="{cat}"}} {int(p_snap["retries"].get(cat, 0))}')
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4; charset=utf-8")
