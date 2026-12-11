import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import (
    get_current_user,
    require_platform_admin,
    TenantSecurityDependency,
    Permission,
    TenantContext,
)
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.diagnostic import TestCatalog
from app.models.inventory import ReagentItem
from app.models.patient import LabPatientRecord
from app.models.qc import QualityControlLot
from app.models.resource import LaboratoryResource
from app.schemas.laboratory import (
    LaboratoryCreate,
    LaboratoryResponse,
    LaboratoryMemberAdd,
    LaboratoryMemberUpdate,
    LaboratoryMemberResponse,
)
from app.services.audit import record_audit_event

router = APIRouter()


@router.get("/{laboratory_id}/dashboard-summary")
async def dashboard_summary(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_ORDER)),
    session: AsyncSession = Depends(get_db),
):
    counters = [select(func.count()).select_from(TestCatalog).scalar_subquery().label("catalog")]
    allowed_counters = (
        (Permission.VIEW_PATIENT, "patients", select(func.count()).select_from(LabPatientRecord)),
        (Permission.MANAGE_INVENTORY, "reagents", select(func.count()).select_from(ReagentItem)),
        (Permission.MANAGE_EQUIPMENT, "resources", select(func.count()).select_from(LaboratoryResource)),
        (Permission.VIEW_QC, "qc_lots", select(func.count()).select_from(QualityControlLot)),
        (Permission.MANAGE_STAFF, "active_members", select(func.count()).select_from(LaboratoryMembership)
         .where(LaboratoryMembership.laboratory_id == laboratory_id, LaboratoryMembership.is_active.is_(True))),
    )
    counters.extend(query.scalar_subquery().label(name) for permission, name, query in allowed_counters
                    if context.has_permission(permission))
    return (await session.execute(select(*counters))).mappings().one()


@router.get(
    "",
    response_model=List[LaboratoryResponse],
    summary="List laboratories accessible to the authenticated user"
)
async def list_laboratories(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> List[LaboratoryResponse]:
    if current_user.is_platform_admin:
        stmt = select(Laboratory).order_by(Laboratory.name)
        res = await session.execute(stmt)
        return list(res.scalars().all())

    # Return only laboratories where user has an active membership
    active_lab_ids = [m.laboratory_id for m in current_user.memberships if m.is_active and m.laboratory.is_active]
    if not active_lab_ids:
        return []

    stmt = select(Laboratory).where(Laboratory.id.in_(active_lab_ids)).order_by(Laboratory.name)
    res = await session.execute(stmt)
    return list(res.scalars().all())


@router.post(
    "",
    response_model=LaboratoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Onboard a new laboratory tenant (Platform Admin only)"
)
async def create_laboratory(
    data: LaboratoryCreate,
    request: Request,
    admin_user: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_db)
) -> LaboratoryResponse:
    clean_code = data.code.upper().strip()
    stmt = select(Laboratory).where(Laboratory.code == clean_code)
    res = await session.execute(stmt)
    if res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Laboratory with code '{clean_code}' already exists"
        )

    lab = Laboratory(
        name=data.name.strip(),
        code=clean_code,
        license_number=data.license_number.strip(),
        is_active=True
    )
    session.add(lab)
    await session.flush()

    if data.owner_email:
        owner = await session.scalar(select(User).where(User.email == data.owner_email.lower(), User.is_active.is_(True)))
        if not owner:
            raise HTTPException(status_code=422, detail="The laboratory owner must register an account first.")
        session.add(LaboratoryMembership(laboratory_id=lab.id, user_id=owner.id, role=LaboratoryRole.LAB_ADMIN))
    client_ip = request.client.host if request.client else None
    await record_audit_event(
        session,
        event_type="LABORATORY_CREATED",
        user_id=admin_user.id,
        laboratory_id=lab.id,
        ip_address=client_ip,
        details={"name": lab.name, "code": lab.code}
    )
    await session.commit()
    return lab


@router.get(
    "/{laboratory_id}/members",
    response_model=List[LaboratoryMemberResponse],
    summary="List staff members of a laboratory tenant"
)
async def list_laboratory_members(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    session: AsyncSession = Depends(get_db)
) -> List[LaboratoryMemberResponse]:
    stmt = select(LaboratoryMembership).where(
        LaboratoryMembership.laboratory_id == laboratory_id
    ).options(selectinload(LaboratoryMembership.user)).order_by(LaboratoryMembership.created_at)

    res = await session.execute(stmt)
    memberships = res.scalars().all()

    return [
        LaboratoryMemberResponse(
            id=m.id,
            laboratory_id=m.laboratory_id,
            user_id=m.user_id,
            user_email=m.user.email if m.user else "unknown",
            user_full_name=m.user.full_name if m.user else "Unknown",
            role=m.role,
            is_active=m.is_active,
            created_at=m.created_at
        )
        for m in memberships
    ]


@router.post(
    "/{laboratory_id}/members",
    response_model=LaboratoryMemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a staff member with a defined role to the laboratory"
)
async def add_laboratory_member(
    laboratory_id: uuid.UUID,
    data: LaboratoryMemberAdd,
    request: Request,
    current_user: User = Depends(get_current_user),
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    session: AsyncSession = Depends(get_db)
) -> LaboratoryMemberResponse:
    # Look up user by email
    stmt = select(User).where(User.email == data.email.lower().strip())
    res = await session.execute(stmt)
    target_user = res.scalar_one_or_none()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User with this email not found. User must register first."
        )

    # Check if membership already exists
    mem_stmt = select(LaboratoryMembership).where(
        LaboratoryMembership.laboratory_id == laboratory_id,
        LaboratoryMembership.user_id == target_user.id
    )
    mem_res = await session.execute(mem_stmt)
    existing_mem = mem_res.scalar_one_or_none()
    if existing_mem:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this laboratory"
        )

    membership = LaboratoryMembership(
        laboratory_id=laboratory_id,
        user_id=target_user.id,
        role=data.role,
        is_active=True
    )
    session.add(membership)
    await session.flush()

    client_ip = request.client.host if request.client else None
    await record_audit_event(
        session,
        event_type="MEMBERSHIP_CREATED",
        user_id=current_user.id,
        laboratory_id=laboratory_id,
        ip_address=client_ip,
        details={
            "target_user_id": str(target_user.id),
            "target_email": target_user.email,
            "role": data.role.value
        }
    )
    await session.commit()

    return LaboratoryMemberResponse(
        id=membership.id,
        laboratory_id=membership.laboratory_id,
        user_id=target_user.id,
        user_email=target_user.email,
        user_full_name=target_user.full_name,
        role=membership.role,
        is_active=membership.is_active,
        created_at=membership.created_at
    )


@router.patch(
    "/{laboratory_id}/members/{target_user_id}",
    response_model=LaboratoryMemberResponse,
    summary="Update laboratory staff role or active status"
)
async def update_laboratory_member(
    laboratory_id: uuid.UUID,
    target_user_id: uuid.UUID,
    data: LaboratoryMemberUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    session: AsyncSession = Depends(get_db)
) -> LaboratoryMemberResponse:
    stmt = select(LaboratoryMembership).where(
        LaboratoryMembership.laboratory_id == laboratory_id,
        LaboratoryMembership.user_id == target_user_id
    ).options(selectinload(LaboratoryMembership.user))
    res = await session.execute(stmt)
    membership = res.scalar_one_or_none()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Laboratory membership not found"
        )

    client_ip = request.client.host if request.client else None
    details = {}
    if data.role is not None:
        details["old_role"] = membership.role.value
        details["new_role"] = data.role.value
        membership.role = data.role
    if data.is_active is not None:
        details["old_active"] = membership.is_active
        details["new_active"] = data.is_active
        membership.is_active = data.is_active

    await record_audit_event(
        session,
        event_type="ROLE_CHANGED" if data.role is not None else "MEMBERSHIP_STATUS_CHANGED",
        user_id=current_user.id,
        laboratory_id=laboratory_id,
        ip_address=client_ip,
        details=details
    )
    await session.commit()

    return LaboratoryMemberResponse(
        id=membership.id,
        laboratory_id=membership.laboratory_id,
        user_id=membership.user_id,
        user_email=membership.user.email if membership.user else "unknown",
        user_full_name=membership.user.full_name if membership.user else "Unknown",
        role=membership.role,
        is_active=membership.is_active,
        created_at=membership.created_at
    )
