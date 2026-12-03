import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import TenantSecurityDependency, Permission, TenantContext
from app.models.resource import LaboratoryResource
from app.schemas.resource import ResourceCreate, ResourceResponse

router = APIRouter()


@router.get(
    "/{laboratory_id}/resources",
    response_model=List[ResourceResponse],
    summary="List tenant-owned resources (Enforced by PostgreSQL Row-Level Security)"
)
async def list_resources(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_EQUIPMENT)),
    session: AsyncSession = Depends(get_db)
) -> List[ResourceResponse]:
    # Query all resources. PostgreSQL RLS ensures only resources matching
    # app.current_tenant_id are returned to the client!
    stmt = select(LaboratoryResource).order_by(LaboratoryResource.created_at)
    res = await session.execute(stmt)
    resources = res.scalars().all()
    return list(resources)


@router.post(
    "/{laboratory_id}/resources",
    response_model=ResourceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new tenant-owned resource (Enforced by PostgreSQL Row-Level Security)"
)
async def create_resource(
    laboratory_id: uuid.UUID,
    data: ResourceCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_EQUIPMENT)),
    session: AsyncSession = Depends(get_db)
) -> ResourceResponse:
    resource = LaboratoryResource(
        laboratory_id=laboratory_id,
        name=data.name.strip(),
        resource_type=data.resource_type.strip(),
        data=data.data
    )
    session.add(resource)
    await session.commit()
    return resource


@router.get(
    "/{laboratory_id}/resources/{resource_id}",
    response_model=ResourceResponse,
    summary="Fetch a specific tenant resource (Protected by RLS)"
)
async def get_resource(
    laboratory_id: uuid.UUID,
    resource_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_EQUIPMENT)),
    session: AsyncSession = Depends(get_db)
) -> ResourceResponse:
    stmt = select(LaboratoryResource).where(LaboratoryResource.id == resource_id)
    res = await session.execute(stmt)
    resource = res.scalar_one_or_none()

    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found in this laboratory tenant"
        )
    return resource
