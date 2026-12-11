from datetime import datetime, timezone
from fastapi import APIRouter, Response, status
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.database import check_db_health


router = APIRouter()


class HealthCheckResponse(BaseModel):
    status: str = Field(description="Operational status: healthy or degraded")
    project: str
    version: str
    environment: str
    database_connected: bool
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
