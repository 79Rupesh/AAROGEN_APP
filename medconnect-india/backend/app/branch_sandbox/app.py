import hashlib
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable, Optional
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from app.core.database import get_db
from .integration import SandboxActor, authenticated_actor, confirm_session
from pydantic import BaseModel, Field
from sqlalchemy import and_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.branch_sandbox.models import (
    SandboxAuditEvent,
    SandboxBranch,
    SandboxBranchAdminMandate,
    SandboxBranchMembership,
    SandboxDenialLog,
    SandboxIdempotencyRecord,
    SandboxInvoice,
    SandboxOwnerTenure,
    SandboxOwnershipReview,
    SandboxOwnershipTransfer,
    SandboxPathologistAssignment,
    SandboxRecordOrigin,
    SandboxSignedReport,
    SandboxSigningKey,
    SandboxWorkHandoff,
)
from app.branch_sandbox.policy import (
    require_fresh_step_up,
    validate_invoice_void_d5,
    validate_pathologist_term,
)


class OwnerClaimRequest(BaseModel):
    candidate_user_id: uuid.UUID
    evidence_ref: str = Field(min_length=3, max_length=255)
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class BranchCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    display_name: str = Field(min_length=2, max_length=255)
    site_evidence_ref: str = Field(min_length=3, max_length=255)
    site_verified: bool = True
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class OwnershipTransferCreateRequest(BaseModel):
    incoming_user_id: uuid.UUID
    mode: str = Field(default="STANDARD", pattern="^(STANDARD|RECOVERY_UNAVAILABLE)$")
    evidence_ref: str = Field(min_length=3, max_length=255)
    expected_tenure_revision: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=255)


class OwnershipTransferDecisionRequest(BaseModel):
    action: str = Field(pattern="^(ACCEPT|APPROVE|REJECT)$")
    reason: str = Field(min_length=5, max_length=255)


class SigningKeyEnrollRequest(BaseModel):
    public_key_hex: str = Field(min_length=32, max_length=128)


class CaseSignRequest(BaseModel):
    case_id: uuid.UUID
    content_hash: str = Field(min_length=16, max_length=64)
    signature_hex: str = Field(min_length=32, max_length=256)
    workstation_attested: bool = True


class WorkHandoffCreateRequest(BaseModel):
    expires_at: Optional[datetime] = None
    record_origin_id: uuid.UUID
    receiving_branch_id: uuid.UUID
    assigned_user_id: uuid.UUID
    purpose: str = Field(min_length=3, max_length=128)


class InvoicePaymentRequest(BaseModel):
    amount: Decimal = Field(gt=0)


class BranchActivateRequest(BaseModel):
    staged_admin_user_id: uuid.UUID
    expected_revision: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class StaffAssignRequest(BaseModel):
    user_id: uuid.UUID
    approved_role: str = Field(pattern="^(BRANCH_ADMIN|RECEPTIONIST|TECHNICIAN|PHLEBOTOMIST)$")
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class AdminMandateRequest(BaseModel):
    branch_membership_id: uuid.UUID
    capability: str = Field(pattern="^(ROSTER_ROUTINE|VOID_UNPAID_INVOICE|BRANCH_PROFILE|WORK_DISPATCH)$")
    ends_at: Optional[datetime] = None
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class PathologistAssignRequest(BaseModel):
    user_id: uuid.UUID
    credential_verifier_id: uuid.UUID
    credential_valid_until: datetime
    is_temporary: bool = False
    ends_at: Optional[datetime] = None
    workstation_attested: bool = True
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class InvoiceVoidRequest(BaseModel):
    reason: str = Field(default="")
    expected_revision: int = Field(ge=1)
    request_uuid: uuid.UUID


class InvoiceRefundRequest(BaseModel):
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=5, max_length=255)


class OwnershipReviewDecisionRequest(BaseModel):
    approve: bool
    reason: str = Field(min_length=5, max_length=255)


class BranchUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    site_evidence_ref: Optional[str] = Field(default=None, min_length=3, max_length=255)
    expected_revision: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class BranchVerifySiteRequest(BaseModel):
    site_evidence_ref: str = Field(min_length=3, max_length=255)
    expected_revision: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class BranchDeactivateRequest(BaseModel):
    expected_revision: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=255)
    request_uuid: uuid.UUID


class PathologistRevokeRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=255)


class LegacyAttributionResolveRequest(BaseModel):
    target_branch_id: uuid.UUID
    authoritative_evidence: bool = False
    conflicting_evidence: bool = False
    evidence_sources: list[str] = Field(default_factory=list)
    reviewer_2_id: Optional[uuid.UUID] = None
    reason: str = Field(min_length=5, max_length=255)


def _body_hash(payload: BaseModel) -> str:
    canonical = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def _set_rls_tenant(session: AsyncSession, lab_id: uuid.UUID) -> None:
    await session.execute(
        text("SELECT set_config('app.current_tenant_id', :tid, true)"),
        {"tid": str(lab_id)},
    )


async def _verify_runtime(session: AsyncSession) -> None:
    safe = await session.scalar(text("""SELECT current_database()='aarogen_auth004_test'
        AND current_user='medconnect_app_user' AND NOT rolsuper AND NOT rolbypassrls
        AND current_setting('row_security')='on' AND inet_server_addr()=inet '127.0.0.1'
        FROM pg_roles WHERE rolname=current_user"""))
    if not safe:
        raise HTTPException(503, "Isolated sandbox runtime required")


async def _record_denial(
    denial_session_factory: Callable[[], AsyncSession],
    actor_id: Optional[uuid.UUID],
    lab_id: Optional[uuid.UUID],
    branch_id: Optional[uuid.UUID],
    operation: str,
    reason_code: str,
) -> None:
    """D7: Separate durable denial sink preserved even when main transaction rolls back."""
    async with denial_session_factory() as ds:
        await _verify_runtime(ds)
        if lab_id is None or actor_id is None:
            from app.services.audit import record_audit_event
            await record_audit_event(ds, "SANDBOX_REQUEST_DENIED", user_id=actor_id,
                                     details={"operation":operation,"reason_code":reason_code})
            await ds.commit()
            return
        await _set_rls_tenant(ds, lab_id)
        ds.add(
            SandboxDenialLog(
                actor_user_id=actor_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                operation=operation,
                reason_code=reason_code,
            )
        )
        await ds.commit()


def create_branch_sandbox_app(
    session_factory: Callable[[], AsyncSession],
    denial_session_factory: Optional[Callable[[], AsyncSession]] = None,
) -> FastAPI:
    """Isolated BRANCH-002 sandbox FastAPI app (never mounted on production app)."""
    app = FastAPI(title="AAROGEN BRANCH-002 Sandbox", version="0.0.1-sandbox")
    denial_sf = denial_session_factory or session_factory

    async def provide_db(request: Request):
        async with session_factory() as session:
            try:
                lab = uuid.UUID(str(request.path_params["lab_id"]))
            except (ValueError, KeyError):
                raise HTTPException(422, "Invalid laboratory identifier") from None
            try:
                await _verify_runtime(session)
                if request.method != "GET":
                    await session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:lab,0))"), {"lab":str(lab)})
                await _set_rls_tenant(session,lab)
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = provide_db
    app.post("/sandbox/laboratories/{lab_id}/session/confirm")(confirm_session)

    # The authorization dependency reads these from Request.path_params. Keep
    # the same decision and denial audit path for both resource variants.
    def access_parameters(*names: str) -> dict:
        return {"parameters": [
            {"in": "path", "name": name, "required": True,
             "schema": {"type": "string"} if name == "operation" else {"type": "string", "format": "uuid"}}
            for name in names
        ]}

    @app.get("/sandbox/laboratories/{lab_id}/branches/{branch_id}/access/{operation}",
             openapi_extra=access_parameters("lab_id", "branch_id", "operation"))
    @app.get("/sandbox/laboratories/{lab_id}/branches/{branch_id}/access/{operation}/{resource}",
             openapi_extra=access_parameters("lab_id", "branch_id", "operation", "resource"))
    async def branch_access_decision(actor: SandboxActor = Depends(authenticated_actor)):
        return {"actor":str(actor.user_id)}

    @app.exception_handler(HTTPException)
    async def rejected(request: Request, exc: HTTPException):
        actor = getattr(request.state,"authenticated_user",None)
        if exc.status_code in (401,403,404,409):
            try:
                lab = uuid.UUID(str(request.path_params["lab_id"]))
                branch = request.path_params.get("branch_id")
                trusted = getattr(request.state, "trusted_lab", False)
                await _record_denial(denial_sf,actor,lab if trusted else None,uuid.UUID(str(branch)) if branch and trusted else None,
                                     request.scope["route"].name, f"DENIED_{exc.status_code}")
            except (SQLAlchemyError, HTTPException):
                return JSONResponse({"detail":"Denial audit unavailable"},status_code=503)
            except ValueError:
                pass
        return JSONResponse({"detail":exc.detail},status_code=exc.status_code,headers=exc.headers)

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request: Request, exc: SQLAlchemyError):
        return JSONResponse({"detail":"Authorization or audit unavailable"},status_code=503)

    async def _require_verified_owner(session: AsyncSession, lab_id: uuid.UUID, user_id: uuid.UUID) -> SandboxOwnerTenure:
        res = await session.execute(
            select(SandboxOwnerTenure).where(
                SandboxOwnerTenure.laboratory_id == lab_id,
                SandboxOwnerTenure.user_id == user_id,
                SandboxOwnerTenure.is_active.is_(True),
                SandboxOwnerTenure.is_verified.is_(True),
                SandboxOwnerTenure.disputed.is_(False),
            )
        )
        tenure = res.scalar_one_or_none()
        if not tenure:
            raise HTTPException(status_code=403, detail="Verified active laboratory owner tenure required.")
        return tenure

    async def _check_idempotency(
        session: AsyncSession,
        actor_id: uuid.UUID,
        lab_id: uuid.UUID,
        operation: str,
        req_uuid: uuid.UUID,
        bhash: str,
    ) -> Optional[dict]:
        res = await session.execute(
            select(SandboxIdempotencyRecord).where(
                SandboxIdempotencyRecord.actor_id == actor_id,
                SandboxIdempotencyRecord.laboratory_id == lab_id,
                SandboxIdempotencyRecord.operation == operation,
                SandboxIdempotencyRecord.request_uuid == req_uuid,
            )
        )
        rec = res.scalar_one_or_none()
        if not rec:
            return None
        if rec.body_hash != bhash:
            raise HTTPException(status_code=409, detail="Idempotency key reused with different request content.")
        return rec.response_body

    @app.post("/sandbox/laboratories/{lab_id}/owner-claims", status_code=201)
    async def verify_first_owner(
        lab_id: uuid.UUID,
        body: OwnerClaimRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        if not actor.is_platform_reviewer:
            raise HTTPException(status_code=403, detail="Independent platform reviewer required.")
        if actor.user_id == body.candidate_user_id:
            raise HTTPException(status_code=403, detail="Self-nomination or self-approval prohibited.")
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))

        existing = (
            await session.execute(
                select(SandboxOwnerTenure).where(
                    SandboxOwnerTenure.laboratory_id == lab_id,
                    SandboxOwnerTenure.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if existing:
            raise HTTPException(status_code=409, detail="Active owner tenure already exists.")

        tenure = SandboxOwnerTenure(
            laboratory_id=lab_id,
            user_id=body.candidate_user_id,
            is_verified=True,
            is_active=True,
            evidence_ref=body.evidence_ref,
        )
        session.add(tenure)
        await session.flush()
        session.add(
            SandboxAuditEvent(
                event_type="OWNER_VERIFIED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                target_ref=f"owner_tenure:{tenure.id}",
                reason=body.reason,
                details={"candidate_user_id": str(body.candidate_user_id)},
            )
        )
        await session.commit()
        return {"tenure_id": str(tenure.id), "laboratory_id": str(lab_id), "owner_user_id": str(tenure.user_id)}

    @app.post("/sandbox/laboratories/{lab_id}/branches", status_code=201)
    async def create_branch(
        lab_id: uuid.UUID,
        body: BranchCreateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        await _require_verified_owner(session, lab_id, actor.user_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))

        norm_code = body.code.strip().upper()
        dup = (
            await session.execute(
                select(SandboxBranch).where(SandboxBranch.laboratory_id == lab_id, SandboxBranch.code == norm_code)
            )
        ).scalar_one_or_none()
        if dup:
            raise HTTPException(status_code=409, detail="Duplicate branch code in laboratory.")

        branch = SandboxBranch(
            laboratory_id=lab_id,
            code=norm_code,
            display_name=body.display_name.strip(),
            status="INACTIVE",
            site_evidence_ref=body.site_evidence_ref,
            site_verified=body.site_verified,
        )
        session.add(branch)
        await session.flush()
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_CREATED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch.id,
                target_ref=f"branch:{branch.id}",
                reason=body.reason,
                details={"code": norm_code, "status": "INACTIVE"},
            )
        )
        await session.commit()
        return {"id": str(branch.id), "code": branch.code, "status": branch.status, "revision": branch.revision}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/activate")
    async def activate_branch(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: BranchActivateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        await _require_verified_owner(session, lab_id, actor.user_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))

        branch = (
            await session.execute(
                select(SandboxBranch).where(SandboxBranch.laboratory_id == lab_id, SandboxBranch.id == branch_id).with_for_update()
            )
        ).scalar_one_or_none()
        if not branch:
            raise HTTPException(status_code=404, detail="Branch not found.")
        if branch.revision != body.expected_revision:
            raise HTTPException(status_code=409, detail="Stale branch revision.")
        if not branch.site_verified:
            raise HTTPException(status_code=409, detail="Unverified site cannot be activated.")

        # Atomically activate branch + accountable Branch Admin
        branch.status = "ACTIVE"
        branch.revision += 1
        admin_mem = SandboxBranchMembership(
            laboratory_id=lab_id,
            branch_id=branch.id,
            user_id=body.staged_admin_user_id,
            approved_role="BRANCH_ADMIN",
            status="ACTIVE",
            grantor_id=actor.user_id,
            reason=body.reason,
        )
        session.add(admin_mem)
        await session.flush()
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_ACTIVATED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch.id,
                target_ref=f"branch:{branch.id}",
                reason=body.reason,
                details={"accountable_admin_membership_id": str(admin_mem.id)},
            )
        )
        await session.commit()
        return {"id": str(branch.id), "status": branch.status, "revision": branch.revision, "admin_membership_id": str(admin_mem.id)}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/admin-mandates", status_code=201)
    async def grant_admin_mandate(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: AdminMandateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        tenure = await _require_verified_owner(session, lab_id, actor.user_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))

        bmem = (
            await session.execute(
                select(SandboxBranchMembership).where(
                    SandboxBranchMembership.id == body.branch_membership_id,
                    SandboxBranchMembership.laboratory_id == lab_id,
                    SandboxBranchMembership.branch_id == branch_id,
                    SandboxBranchMembership.approved_role == "BRANCH_ADMIN",
                    SandboxBranchMembership.status == "ACTIVE",
                )
            )
        ).scalar_one_or_none()
        if not bmem:
            raise HTTPException(status_code=409, detail="Target must be an active BRANCH_ADMIN on this branch.")

        mandate = SandboxBranchAdminMandate(
            laboratory_id=lab_id,
            branch_membership_id=bmem.id,
            owner_tenure_id=tenure.id,
            capability=body.capability,
            ends_at=body.ends_at,
        )
        session.add(mandate)
        await session.flush()
        session.add(
            SandboxAuditEvent(
                event_type="ADMIN_MANDATE_GRANTED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=f"mandate:{mandate.id}",
                reason=body.reason,
                details={"capability": body.capability},
            )
        )
        await session.commit()
        return {"mandate_id": str(mandate.id), "capability": mandate.capability}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/staff-assignments", status_code=201)
    async def assign_branch_staff(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: StaffAssignRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        now = datetime.now(timezone.utc)
        if body.user_id == actor.user_id:
            raise HTTPException(status_code=403, detail="Self-grant prohibited.")

        # Owner may assign any routine/admin role; Branch Admin with ROSTER_ROUTINE mandate cannot appoint BRANCH_ADMIN
        owner = (
            await session.execute(
                select(SandboxOwnerTenure).where(
                    SandboxOwnerTenure.laboratory_id == lab_id,
                    SandboxOwnerTenure.user_id == actor.user_id,
                    SandboxOwnerTenure.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()

        if not owner:
            if body.approved_role == "BRANCH_ADMIN":
                raise HTTPException(status_code=403, detail="Only verified owner can appoint a Branch Admin.")
            mandate = (
                await session.execute(
                    select(SandboxBranchAdminMandate)
                    .join(SandboxBranchMembership, SandboxBranchMembership.id == SandboxBranchAdminMandate.branch_membership_id)
                    .where(
                        SandboxBranchMembership.laboratory_id == lab_id,
                        SandboxBranchMembership.branch_id == branch_id,
                        SandboxBranchMembership.user_id == actor.user_id,
                        SandboxBranchMembership.status == "ACTIVE",
                        SandboxBranchAdminMandate.capability == "ROSTER_ROUTINE",
                        SandboxBranchAdminMandate.revoked_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            if not mandate:
                raise HTTPException(status_code=403, detail="ROSTER_ROUTINE mandate at this branch required.")

        mem = SandboxBranchMembership(
            laboratory_id=lab_id,
            branch_id=branch_id,
            user_id=body.user_id,
            approved_role=body.approved_role,
            status="ACTIVE",
            starts_at=body.starts_at or now,
            ends_at=body.ends_at,
            grantor_id=actor.user_id,
            reason=body.reason,
        )
        session.add(mem)
        await session.flush()
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_STAFF_ASSIGNED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=f"branch_membership:{mem.id}",
                reason=body.reason,
                details={"approved_role": body.approved_role, "user_id": str(body.user_id)},
            )
        )
        await session.commit()
        return {"membership_id": str(mem.id), "approved_role": mem.approved_role}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/pathologist-assignments", status_code=201)
    async def assign_pathologist(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: PathologistAssignRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        await _require_verified_owner(session, lab_id, actor.user_id)
        if not body.workstation_attested:
            raise HTTPException(status_code=403, detail="Remote verification/signing is disabled in BRANCH-002.")
        now = datetime.now(timezone.utc)
        validate_pathologist_term(body.is_temporary, now, body.ends_at, body.credential_valid_until)

        pa = SandboxPathologistAssignment(
            laboratory_id=lab_id,
            branch_id=branch_id,
            user_id=body.user_id,
            credential_verifier_id=body.credential_verifier_id,
            credential_valid_until=body.credential_valid_until,
            is_temporary=body.is_temporary,
            starts_at=now,
            ends_at=body.ends_at,
            workstation_attested=body.workstation_attested,
        )
        session.add(pa)
        await session.flush()
        session.add(
            SandboxAuditEvent(
                event_type="PATHOLOGIST_ASSIGNED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=f"pathologist_assignment:{pa.id}",
                reason=body.reason,
                details={"is_temporary": body.is_temporary},
            )
        )
        await session.commit()
        return {"assignment_id": str(pa.id), "is_temporary": pa.is_temporary}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/invoices/{invoice_id}/void")
    async def void_unpaid_invoice(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        invoice_id: uuid.UUID,
        body: InvoiceVoidRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        """D5 Clarification:
        - Branch Admin can void ONLY unpaid invoices belonging to their explicitly assigned branch.
        - Mandatory reason and permanent audit record required.
        - Paid or partially paid invoices cannot be voided.
        """
        await _set_rls_tenant(session, lab_id)
        now = datetime.now(timezone.utc)
        bhash = _body_hash(body)
        # 1. Must be an active BRANCH_ADMIN explicitly assigned to THIS branch (and active branch)
        admin_mem = (
            await session.execute(
                select(SandboxBranchMembership)
                .join(SandboxBranch, and_(SandboxBranch.id == SandboxBranchMembership.branch_id, SandboxBranch.laboratory_id == SandboxBranchMembership.laboratory_id))
                .where(
                    SandboxBranchMembership.laboratory_id == lab_id,
                    SandboxBranchMembership.branch_id == branch_id,
                    SandboxBranchMembership.user_id == actor.user_id,
                    SandboxBranchMembership.approved_role == "BRANCH_ADMIN",
                    SandboxBranchMembership.status == "ACTIVE",
                    SandboxBranchMembership.revoked_at.is_(None),
                    SandboxBranch.status == "ACTIVE",
                )
            )
        ).scalar_one_or_none()
        if not admin_mem:
            raise HTTPException(status_code=403, detail="Only an active Branch Admin explicitly assigned to this branch may void unpaid invoices.")

        # 2. Lock invoice row in this branch
        inv = (
            await session.execute(
                select(SandboxInvoice).where(
                    SandboxInvoice.id == invoice_id,
                    SandboxInvoice.laboratory_id == lab_id,
                    SandboxInvoice.branch_id == branch_id,
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not inv:
            raise HTTPException(status_code=404, detail="Invoice not found in this assigned branch.")

        cached = await _check_idempotency(session, actor.user_id, lab_id, f"VOID_INVOICE:{invoice_id}", body.request_uuid, bhash)
        if cached is not None:
            return cached

        if inv.revision != body.expected_revision:
            raise HTTPException(status_code=409, detail="Stale invoice revision.")

        clean_reason = validate_invoice_void_d5(
            invoice_status=inv.status,
            paid_amount=Decimal(str(inv.paid_amount)),
            reason=body.reason,
        )

        inv.status = "VOIDED"
        inv.void_reason = clean_reason
        inv.voided_by = actor.user_id
        inv.voided_at = now
        inv.revision += 1

        audit = SandboxAuditEvent(
            event_type="INVOICE_VOIDED",
            actor_user_id=actor.user_id,
            laboratory_id=lab_id,
            branch_id=branch_id,
            target_ref=f"invoice:{inv.id}",
            reason=clean_reason,
            details={"previous_status": "UNPAID", "new_status": "VOIDED", "total_amount": float(inv.total_amount)},
        )
        session.add(audit)
        resp_payload = {"invoice_id": str(inv.id), "branch_id": str(branch_id), "status": inv.status, "revision": inv.revision}
        session.add(
            SandboxIdempotencyRecord(
                actor_id=actor.user_id,
                laboratory_id=lab_id,
                operation=f"VOID_INVOICE:{invoice_id}",
                request_uuid=body.request_uuid,
                body_hash=bhash,
                status_code=200,
                response_body=resp_payload,
            )
        )
        await session.commit()
        return resp_payload

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/invoices/{invoice_id}/refund")
    async def refund_or_settle_invoice(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        invoice_id: uuid.UUID,
        body: InvoiceRefundRequest,
        actor: SandboxActor = Depends(authenticated_actor),
    ):
        """D5 Clarification: Refunds and settlements require separate authorization."""
        raise HTTPException(
            status_code=403,
            detail="Refunds and settlements require separate authorization outside Branch Admin invoice voiding.",
        )

    @app.post("/sandbox/laboratories/{lab_id}/ownership-reviews/{review_id}/decisions")
    async def decide_legacy_ownership_review(
        lab_id: uuid.UUID,
        review_id: uuid.UUID,
        body: OwnershipReviewDecisionRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        """D6: Two distinct case-authorized reviewers required to release LEGACY_UNASSIGNED."""
        await _set_rls_tenant(session, lab_id)
        rev = (
            await session.execute(
                select(SandboxOwnershipReview).where(
                    SandboxOwnershipReview.id == review_id,
                    SandboxOwnershipReview.laboratory_id == lab_id,
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not rev:
            raise HTTPException(status_code=404, detail="Ownership review case not found.")
        if rev.state != "PENDING":
            raise HTTPException(status_code=409, detail="Review already decided.")

        if not body.approve:
            rev.state = "REJECTED"
            await session.commit()
            return {"review_id": str(rev.id), "state": rev.state}

        if not rev.reviewer_1_id:
            rev.reviewer_1_id = actor.user_id
            await session.commit()
            return {"review_id": str(rev.id), "state": "PENDING_SECOND_REVIEWER"}

        if rev.reviewer_1_id == actor.user_id:
            raise HTTPException(status_code=403, detail="Two distinct case-authorized reviewers are required.")

        rev.reviewer_2_id = actor.user_id
        rev.state = "APPROVED"
        origin = (
            await session.execute(
                select(SandboxRecordOrigin).where(
                    SandboxRecordOrigin.id == rev.record_origin_id,
                    SandboxRecordOrigin.laboratory_id == lab_id,
                )
            )
        ).scalar_one()
        origin.origin_branch_id = rev.candidate_branch_id
        origin.attribution_state = "ASSIGNED"
        origin.revision += 1
        session.add(
            SandboxAuditEvent(
                event_type="LEGACY_ATTRIBUTION_DECIDED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=rev.candidate_branch_id,
                target_ref=f"record_origin:{origin.id}",
                reason=body.reason,
                details={"reviewer_1": str(rev.reviewer_1_id), "reviewer_2": str(rev.reviewer_2_id)},
            )
        )
        await session.commit()
        return {"review_id": str(rev.id), "state": rev.state, "origin_branch_id": str(origin.origin_branch_id)}

    @app.get("/sandbox/laboratories/{lab_id}/operations/summary")
    async def owner_operations_summary(
        lab_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        """D2: Owner aggregate summary with small-cell suppression (< 5)."""
        await _set_rls_tenant(session, lab_id)
        await _require_verified_owner(session, lab_id, actor.user_id)
        snapshot = await session.scalar(text("SELECT counts FROM branch_sandbox.published_summaries WHERE laboratory_id=:lab"),
                                        {"lab":lab_id})
        if snapshot is None:
            sites = (await session.scalars(select(SandboxBranch.id).where(SandboxBranch.laboratory_id==lab_id))).all()
            snapshot = {str(site): "<5 (suppressed)" for site in sites}
        return {"laboratory_id":str(lab_id),"branch_invoice_counts":snapshot}

    # --- D1: Ownership Transfer & Outgoing-Owner-Unavailable Recovery ---
    @app.post("/sandbox/laboratories/{lab_id}/ownership-transfers", status_code=202)
    async def request_ownership_transfer(
        lab_id: uuid.UUID,
        body: OwnershipTransferCreateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))
        tenure = (
            await session.execute(
                select(SandboxOwnerTenure).where(
                    SandboxOwnerTenure.laboratory_id == lab_id,
                    SandboxOwnerTenure.is_active.is_(True),
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not tenure:
            raise HTTPException(status_code=404, detail="No active owner tenure.")
        if tenure.revision != body.expected_tenure_revision:
            raise HTTPException(status_code=409, detail="Stale owner tenure revision.")
        if body.mode == "STANDARD" and actor.user_id != tenure.user_id:
            raise HTTPException(status_code=403, detail="Only current owner may initiate standard transfer.")
        if body.mode == "RECOVERY_UNAVAILABLE" and not actor.is_platform_reviewer:
            raise HTTPException(status_code=403, detail="Platform reviewer required for unavailable-owner recovery.")
        if body.incoming_user_id == tenure.user_id:
            raise HTTPException(status_code=409, detail="Incoming owner must differ from outgoing owner.")

        transfer = SandboxOwnershipTransfer(
            laboratory_id=lab_id,
            from_tenure_id=tenure.id,
            incoming_user_id=body.incoming_user_id,
            mode=body.mode,
            evidence_ref=body.evidence_ref,
            expected_tenure_revision=tenure.revision,
        )
        session.add(transfer)
        await session.commit()
        return {"transfer_id": str(transfer.id), "state": transfer.state, "mode": transfer.mode}

    @app.post("/sandbox/laboratories/{lab_id}/ownership-transfers/{transfer_id}/decisions")
    async def decide_ownership_transfer(
        lab_id: uuid.UUID,
        transfer_id: uuid.UUID,
        body: OwnershipTransferDecisionRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))
        tr = (
            await session.execute(
                select(SandboxOwnershipTransfer).where(
                    SandboxOwnershipTransfer.id == transfer_id,
                    SandboxOwnershipTransfer.laboratory_id == lab_id,
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not tr:
            raise HTTPException(status_code=404, detail="Transfer request not found.")
        if tr.state != "PENDING":
            raise HTTPException(status_code=409, detail="Transfer already decided.")

        if body.action == "REJECT":
            tr.state = "REJECTED"
            await session.commit()
            return {"transfer_id": str(tr.id), "state": tr.state}

        if body.action == "ACCEPT":
            if actor.user_id != tr.incoming_user_id:
                raise HTTPException(status_code=403, detail="Only incoming owner may accept.")
            tr.incoming_accepted = True
            await session.commit()
            return {"transfer_id": str(tr.id), "incoming_accepted": True, "state": tr.state}

        # APPROVE by independent platform reviewer(s)
        if not actor.is_platform_reviewer or actor.user_id == tr.incoming_user_id:
            raise HTTPException(status_code=403, detail="Independent platform reviewer required.")
        if not tr.incoming_accepted:
            raise HTTPException(status_code=409, detail="Incoming owner acceptance required first.")

        if tr.mode == "RECOVERY_UNAVAILABLE":
            if not tr.reviewer_1_id:
                tr.reviewer_1_id = actor.user_id
                await session.commit()
                return {"transfer_id": str(tr.id), "state": "PENDING_SECOND_REVIEWER"}
            if tr.reviewer_1_id == actor.user_id:
                raise HTTPException(status_code=403, detail="Two distinct independent reviewers required.")
            tr.reviewer_2_id = actor.user_id
        else:
            tr.reviewer_1_id = actor.user_id

        old_tenure = (
            await session.execute(
                select(SandboxOwnerTenure).where(
                    SandboxOwnerTenure.id == tr.from_tenure_id,
                    SandboxOwnerTenure.is_active.is_(True),
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not old_tenure or old_tenure.revision != tr.expected_tenure_revision:
            raise HTTPException(status_code=409, detail="Concurrent ownership change detected.")

        now = datetime.now(timezone.utc)
        old_tenure.is_active = False
        old_tenure.valid_to = now
        old_tenure.revision += 1
        new_tenure = SandboxOwnerTenure(
            laboratory_id=lab_id,
            user_id=tr.incoming_user_id,
            is_verified=True,
            is_active=True,
            evidence_ref=tr.evidence_ref,
        )
        tr.state = "APPROVED"
        session.add(new_tenure)
        session.add(
            SandboxAuditEvent(
                event_type="OWNERSHIP_TRANSFERRED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                target_ref=f"owner_tenure:{new_tenure.id}",
                reason=body.reason,
                details={"from_user": str(old_tenure.user_id), "to_user": str(new_tenure.user_id)},
            )
        )
        await session.commit()
        return {"transfer_id": str(tr.id), "state": tr.state, "new_owner_user_id": str(new_tenure.user_id)}

    # --- D3: Staff Revocation & Live Branch Worklist Check ---
    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/staff-assignments/{membership_id}/revoke")
    async def revoke_branch_staff(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        membership_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        await _require_verified_owner(session, lab_id, actor.user_id)
        mem = (
            await session.execute(
                select(SandboxBranchMembership).where(
                    SandboxBranchMembership.id == membership_id,
                    SandboxBranchMembership.laboratory_id == lab_id,
                    SandboxBranchMembership.branch_id == branch_id,
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not mem:
            raise HTTPException(status_code=404, detail="Branch membership not found.")
        mem.status = "REVOKED"
        mem.revoked_at = datetime.now(timezone.utc)
        mem.revision += 1
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_STAFF_REVOKED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=f"branch_membership:{mem.id}",
                reason="Staff assignment revoked",
                details={"user_id": str(mem.user_id)},
            )
        )
        await session.commit()
        return {"membership_id": str(mem.id), "status": mem.status}

    @app.get("/sandbox/laboratories/{lab_id}/branches/{branch_id}/worklist")
    async def get_branch_worklist(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        now = datetime.now(timezone.utc)
        mem = (
            await session.execute(
                select(SandboxBranchMembership)
                .join(SandboxBranch, and_(SandboxBranch.id == SandboxBranchMembership.branch_id, SandboxBranch.laboratory_id == SandboxBranchMembership.laboratory_id))
                .where(
                    SandboxBranchMembership.laboratory_id == lab_id,
                    SandboxBranchMembership.branch_id == branch_id,
                    SandboxBranchMembership.user_id == actor.user_id,
                    SandboxBranchMembership.status == "ACTIVE",
                    SandboxBranchMembership.revoked_at.is_(None),
                    SandboxBranch.status == "ACTIVE",
                )
            )
        ).scalar_one_or_none()
        if mem is None:
            from .integration import allowed
            if await allowed(session, branch_id, "WORKLIST"):
                return {"laboratory_id": str(lab_id), "branch_id": str(branch_id), "role": "PATHOLOGIST"}
        if not mem or (mem.ends_at and mem.ends_at <= now):
            raise HTTPException(status_code=403, detail="Active explicit branch assignment required.")
        return {"laboratory_id": str(lab_id), "branch_id": str(branch_id), "role": mem.approved_role}

    # --- D4: Pathologist Personal Signing Key & Case Signing ---
    @app.post("/sandbox/laboratories/{lab_id}/signing-keys/enroll", status_code=201)
    async def enroll_sandbox_signing_key(
        lab_id: uuid.UUID,
        body: SigningKeyEnrollRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        # Rotate any existing active key for this pathologist
        old_keys = (
            await session.execute(
                select(SandboxSigningKey).where(
                    SandboxSigningKey.laboratory_id == lab_id,
                    SandboxSigningKey.user_id == actor.user_id,
                    SandboxSigningKey.is_active.is_(True),
                )
            )
        ).scalars().all()
        now = datetime.now(timezone.utc)
        for k in old_keys:
            k.is_active = False
            k.revoked_at = now
        key = SandboxSigningKey(laboratory_id=lab_id, user_id=actor.user_id, public_key_hex=body.public_key_hex, is_active=True)
        session.add(key)
        await session.commit()
        return {"key_id": str(key.id), "is_active": key.is_active}

    @app.post("/sandbox/laboratories/{lab_id}/signing-keys/{key_id}/revoke")
    async def revoke_sandbox_signing_key(
        lab_id: uuid.UUID,
        key_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        key = (
            await session.execute(
                select(SandboxSigningKey).where(
                    SandboxSigningKey.id == key_id,
                    SandboxSigningKey.laboratory_id == lab_id,
                    SandboxSigningKey.user_id == actor.user_id,
                )
            )
        ).scalar_one_or_none()
        if not key:
            raise HTTPException(status_code=404, detail="Signing key not found.")
        key.is_active = False
        key.revoked_at = datetime.now(timezone.utc)
        await session.commit()
        return {"key_id": str(key.id), "is_active": False}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/cases/sign", status_code=201)
    async def sign_branch_case(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: CaseSignRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        if not body.workstation_attested:
            raise HTTPException(status_code=403, detail="Remote signing disabled.")
        now = datetime.now(timezone.utc)
        pa = (
            await session.execute(
                select(SandboxPathologistAssignment).where(
                    SandboxPathologistAssignment.laboratory_id == lab_id,
                    SandboxPathologistAssignment.branch_id == branch_id,
                    SandboxPathologistAssignment.user_id == actor.user_id,
                    SandboxPathologistAssignment.revoked_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if not pa or (pa.ends_at and pa.ends_at <= now) or pa.credential_valid_until <= now:
            raise HTTPException(status_code=403, detail="Active non-expired branch pathologist assignment required.")

        key = (
            await session.execute(
                select(SandboxSigningKey).where(
                    SandboxSigningKey.laboratory_id == lab_id,
                    SandboxSigningKey.user_id == actor.user_id,
                    SandboxSigningKey.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if not key:
            raise HTTPException(status_code=403, detail="Active personal Ed25519 signing key required.")

        rep = SandboxSignedReport(
            laboratory_id=lab_id,
            branch_id=branch_id,
            case_id=body.case_id,
            signer_user_id=actor.user_id,
            signing_key_id=key.id,
            content_hash=body.content_hash,
            signature_hex=body.signature_hex,
        )
        session.add(rep)
        await session.commit()
        return {"report_id": str(rep.id), "signing_key_id": str(key.id), "version": rep.version}

    # --- D5: Same-lab Handoffs & Receptionist Payment ---
    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/work-handoffs", status_code=201)
    async def create_work_handoff(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: WorkHandoffCreateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        recv_branch = (
            await session.execute(
                select(SandboxBranch).where(
                    SandboxBranch.id == body.receiving_branch_id,
                    SandboxBranch.laboratory_id == lab_id,
                    SandboxBranch.status == "ACTIVE",
                )
            )
        ).scalar_one_or_none()
        if not recv_branch:
            raise HTTPException(status_code=403, detail="Receiving branch must be an active same-lab branch.")
        term_id = None
        deadline = body.expires_at
        if body.purpose == "VERIFY":
            now = datetime.now(timezone.utc)
            term = await session.scalar(select(SandboxPathologistAssignment).where(
                SandboxPathologistAssignment.laboratory_id == lab_id,
                SandboxPathologistAssignment.branch_id == body.receiving_branch_id,
                SandboxPathologistAssignment.user_id == body.assigned_user_id,
                SandboxPathologistAssignment.revoked_at.is_(None),
                SandboxPathologistAssignment.starts_at <= now,
                SandboxPathologistAssignment.credential_valid_until > now,
                (SandboxPathologistAssignment.ends_at.is_(None)) | (SandboxPathologistAssignment.ends_at > now),
            ).order_by(SandboxPathologistAssignment.starts_at.desc()).limit(1))
            if not term:
                raise HTTPException(403, "Active professional term required")
            end = min(term.ends_at or term.credential_valid_until, term.credential_valid_until)
            deadline = deadline or end
            if deadline.tzinfo is None or not now < deadline <= end:
                raise HTTPException(422, "Case deadline must fall within the professional term")
            term_id = term.id
        handoff = SandboxWorkHandoff(
            laboratory_id=lab_id,
            record_origin_id=body.record_origin_id,
            sending_branch_id=branch_id,
            receiving_branch_id=body.receiving_branch_id,
            professional_term_id=term_id, expires_at=deadline,
            assigned_user_id=body.assigned_user_id,
            purpose=body.purpose,
            status="PROPOSED",
        )
        session.add(handoff)
        await session.commit()
        return {"handoff_id": str(handoff.id), "status": handoff.status}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/work-handoffs/{handoff_id}/acknowledge")
    async def acknowledge_work_handoff(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        handoff_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        hf = (
            await session.execute(
                select(SandboxWorkHandoff).where(
                    SandboxWorkHandoff.id == handoff_id,
                    SandboxWorkHandoff.laboratory_id == lab_id,
                    SandboxWorkHandoff.receiving_branch_id == branch_id,
                )
            )
        ).scalar_one_or_none()
        if not hf:
            raise HTTPException(status_code=404, detail="Handoff not found for receiving branch.")
        hf.status = "ACCEPTED"
        await session.commit()
        return {"handoff_id": str(hf.id), "status": hf.status}

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/invoices/{invoice_id}/payments")
    async def receive_invoice_payment(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        invoice_id: uuid.UUID,
        body: InvoicePaymentRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        rec_mem = (
            await session.execute(
                select(SandboxBranchMembership).where(
                    SandboxBranchMembership.laboratory_id == lab_id,
                    SandboxBranchMembership.branch_id == branch_id,
                    SandboxBranchMembership.user_id == actor.user_id,
                    SandboxBranchMembership.approved_role == "RECEPTIONIST",
                    SandboxBranchMembership.status == "ACTIVE",
                    SandboxBranchMembership.revoked_at.is_(None),
                )
            )
        ).scalar_one_or_none()
        if not rec_mem:
            raise HTTPException(status_code=403, detail="Active Receptionist assigned to this branch required.")
        inv = (
            await session.execute(
                select(SandboxInvoice).where(
                    SandboxInvoice.id == invoice_id,
                    SandboxInvoice.laboratory_id == lab_id,
                    SandboxInvoice.branch_id == branch_id,
                ).with_for_update()
            )
        ).scalar_one_or_none()
        if not inv or inv.status == "VOIDED":
            raise HTTPException(status_code=409, detail="Invoice cannot accept payment.")
        inv.paid_amount = Decimal(str(inv.paid_amount)) + body.amount
        inv.status = "PAID" if Decimal(str(inv.paid_amount)) >= Decimal(str(inv.total_amount)) else "PARTIALLY_PAID"
        inv.revision += 1
        await session.commit()
        return {"invoice_id": str(inv.id), "status": inv.status, "paid_amount": float(inv.paid_amount)}

    @app.get("/sandbox/laboratories/{lab_id}/branches", name="list_branches")
    async def list_branches(
        lab_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        is_owner = await session.scalar(
            select(SandboxOwnerTenure.id).where(
                SandboxOwnerTenure.laboratory_id == lab_id,
                SandboxOwnerTenure.user_id == actor.user_id,
                SandboxOwnerTenure.is_verified.is_(True),
                SandboxOwnerTenure.is_active.is_(True),
                SandboxOwnerTenure.disputed.is_(False),
            )
        )
        if is_owner or actor.is_platform_reviewer:
            rows = (
                await session.execute(
                    select(SandboxBranch)
                    .where(SandboxBranch.laboratory_id == lab_id)
                    .order_by(SandboxBranch.created_at.asc())
                )
            ).scalars().all()
        else:
            now = datetime.now(timezone.utc)
            staff_branch_ids = (
                await session.execute(
                    select(SandboxBranchMembership.branch_id).where(
                        SandboxBranchMembership.laboratory_id == lab_id,
                        SandboxBranchMembership.user_id == actor.user_id,
                        SandboxBranchMembership.status == "ACTIVE",
                        SandboxBranchMembership.revoked_at.is_(None),
                        SandboxBranchMembership.starts_at <= now,
                    )
                )
            ).scalars().all()
            path_branch_ids = (
                await session.execute(
                    select(SandboxPathologistAssignment.branch_id).where(
                        SandboxPathologistAssignment.laboratory_id == lab_id,
                        SandboxPathologistAssignment.user_id == actor.user_id,
                        SandboxPathologistAssignment.revoked_at.is_(None),
                        SandboxPathologistAssignment.starts_at <= now,
                    )
                )
            ).scalars().all()
            allowed_ids = list({*staff_branch_ids, *path_branch_ids})
            if not allowed_ids:
                return {"branches": []}
            rows = (
                await session.execute(
                    select(SandboxBranch)
                    .where(
                        SandboxBranch.laboratory_id == lab_id,
                        SandboxBranch.id.in_(allowed_ids),
                    )
                    .order_by(SandboxBranch.created_at.asc())
                )
            ).scalars().all()
        return {
            "branches": [
                {
                    "branch_id": str(b.id),
                    "laboratory_id": str(b.laboratory_id),
                    "code": b.code,
                    "display_name": b.display_name,
                    "status": b.status,
                    "site_verified": b.site_verified,
                    "site_evidence_ref": b.site_evidence_ref,
                    "revision": b.revision,
                }
                for b in rows
            ]
        }

    @app.get("/sandbox/laboratories/{lab_id}/branches/assigned", name="list_assigned_branches")
    async def list_assigned_branches(
        lab_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        now = datetime.now(timezone.utc)
        staff_branch_ids = (
            await session.execute(
                select(SandboxBranchMembership.branch_id).where(
                    SandboxBranchMembership.laboratory_id == lab_id,
                    SandboxBranchMembership.user_id == actor.user_id,
                    SandboxBranchMembership.status == "ACTIVE",
                    SandboxBranchMembership.revoked_at.is_(None),
                    SandboxBranchMembership.starts_at <= now,
                )
            )
        ).scalars().all()
        path_branch_ids = (
            await session.execute(
                select(SandboxPathologistAssignment.branch_id).where(
                    SandboxPathologistAssignment.laboratory_id == lab_id,
                    SandboxPathologistAssignment.user_id == actor.user_id,
                    SandboxPathologistAssignment.revoked_at.is_(None),
                    SandboxPathologistAssignment.starts_at <= now,
                )
            )
        ).scalars().all()
        assigned_ids = list({*staff_branch_ids, *path_branch_ids})
        if not assigned_ids:
            return {"branches": []}
        rows = (
            await session.execute(
                select(SandboxBranch)
                .where(SandboxBranch.laboratory_id == lab_id, SandboxBranch.id.in_(assigned_ids))
                .order_by(SandboxBranch.created_at.asc())
            )
        ).scalars().all()
        return {
            "branches": [
                {
                    "branch_id": str(b.id),
                    "code": b.code,
                    "display_name": b.display_name,
                    "status": b.status,
                    "site_verified": b.site_verified,
                    "revision": b.revision,
                }
                for b in rows
            ]
        }

    @app.patch("/sandbox/laboratories/{lab_id}/branches/{branch_id}", name="update_branch")
    async def update_branch(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: BranchUpdateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))
        branch = (
            await session.execute(
                select(SandboxBranch)
                .where(SandboxBranch.id == branch_id, SandboxBranch.laboratory_id == lab_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not branch:
            raise HTTPException(status_code=404, detail="Branch not found.")
        if branch.revision != body.expected_revision:
            raise HTTPException(status_code=409, detail="Branch revision conflict.")
        if body.display_name is not None:
            branch.display_name = body.display_name.strip()
        if body.site_evidence_ref is not None:
            branch.site_evidence_ref = body.site_evidence_ref.strip()
        branch.revision += 1
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_UPDATED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=str(branch.id),
                reason=body.reason.strip(),
                details={"revision": branch.revision, "display_name": branch.display_name},
            )
        )
        await session.commit()
        return {
            "branch_id": str(branch.id),
            "display_name": branch.display_name,
            "site_evidence_ref": branch.site_evidence_ref,
            "status": branch.status,
            "revision": branch.revision,
        }

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/verify-site", name="verify_branch_site")
    async def verify_branch_site(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: BranchVerifySiteRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))
        await _require_verified_owner(session, lab_id, actor.user_id)
        branch = (
            await session.execute(
                select(SandboxBranch)
                .where(SandboxBranch.id == branch_id, SandboxBranch.laboratory_id == lab_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not branch:
            raise HTTPException(status_code=404, detail="Branch not found.")
        if branch.revision != body.expected_revision:
            raise HTTPException(status_code=409, detail="Branch revision conflict.")
        branch.site_verified = True
        branch.site_evidence_ref = body.site_evidence_ref.strip()
        branch.revision += 1
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_SITE_VERIFIED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=str(branch.id),
                reason=body.reason.strip(),
                details={"site_evidence_ref": branch.site_evidence_ref, "revision": branch.revision},
            )
        )
        await session.commit()
        return {
            "branch_id": str(branch.id),
            "site_verified": branch.site_verified,
            "site_evidence_ref": branch.site_evidence_ref,
            "revision": branch.revision,
        }

    @app.post("/sandbox/laboratories/{lab_id}/branches/{branch_id}/deactivate", name="deactivate_branch")
    async def deactivate_branch(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        body: BranchDeactivateRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))
        await _require_verified_owner(session, lab_id, actor.user_id)
        branch = (
            await session.execute(
                select(SandboxBranch)
                .where(SandboxBranch.id == branch_id, SandboxBranch.laboratory_id == lab_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not branch:
            raise HTTPException(status_code=404, detail="Branch not found.")
        if branch.revision != body.expected_revision:
            raise HTTPException(status_code=409, detail="Branch revision conflict.")
        if branch.status == "DEACTIVATED":
            raise HTTPException(status_code=409, detail="Branch is already deactivated.")
        branch.status = "DEACTIVATED"
        branch.revision += 1
        session.add(
            SandboxAuditEvent(
                event_type="BRANCH_DEACTIVATED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=str(branch.id),
                reason=body.reason.strip(),
                details={"revision": branch.revision},
            )
        )
        await session.commit()
        return {"branch_id": str(branch.id), "status": branch.status, "revision": branch.revision}

    @app.get("/sandbox/laboratories/{lab_id}/branches/{branch_id}/audit-history", name="branch_audit_history")
    async def branch_audit_history(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        rows = (
            await session.execute(
                select(SandboxAuditEvent)
                .where(
                    SandboxAuditEvent.laboratory_id == lab_id,
                    SandboxAuditEvent.branch_id == branch_id,
                )
                .order_by(SandboxAuditEvent.created_at.desc())
                .limit(100)
            )
        ).scalars().all()
        return {
            "events": [
                {
                    "id": str(ev.id),
                    "event_type": ev.event_type,
                    "actor_user_id": str(ev.actor_user_id),
                    "target_ref": ev.target_ref,
                    "reason": ev.reason,
                    "details": ev.details,
                    "created_at": ev.created_at.isoformat(),
                }
                for ev in rows
            ]
        }

    @app.post(
        "/sandbox/laboratories/{lab_id}/branches/{branch_id}/pathologist-assignments/{assignment_id}/revoke",
        name="revoke_pathologist_assignment",
    )
    async def revoke_pathologist_assignment(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        assignment_id: uuid.UUID,
        body: PathologistRevokeRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        now = datetime.now(timezone.utc)
        require_fresh_step_up(actor.step_up_at, now)
        await _require_verified_owner(session, lab_id, actor.user_id)
        pa = (
            await session.execute(
                select(SandboxPathologistAssignment)
                .where(
                    SandboxPathologistAssignment.id == assignment_id,
                    SandboxPathologistAssignment.laboratory_id == lab_id,
                    SandboxPathologistAssignment.branch_id == branch_id,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not pa:
            raise HTTPException(status_code=404, detail="Pathologist assignment not found.")
        if pa.revoked_at is not None:
            raise HTTPException(status_code=409, detail="Pathologist assignment already revoked.")
        pa.revoked_at = now
        session.add(
            SandboxAuditEvent(
                event_type="PATHOLOGIST_ASSIGNMENT_REVOKED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=branch_id,
                target_ref=str(pa.id),
                reason=body.reason.strip(),
                details={"pathologist_user_id": str(pa.user_id)},
            )
        )
        await session.commit()
        return {"assignment_id": str(pa.id), "revoked_at": pa.revoked_at.isoformat()}

    @app.get("/sandbox/laboratories/{lab_id}/branches/{branch_id}/handoffs", name="list_branch_handoffs")
    async def list_branch_handoffs(
        lab_id: uuid.UUID,
        branch_id: uuid.UUID,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        rows = (
            await session.execute(
                select(SandboxWorkHandoff)
                .where(
                    SandboxWorkHandoff.laboratory_id == lab_id,
                    (SandboxWorkHandoff.origin_branch_id == branch_id)
                    | (SandboxWorkHandoff.receiving_branch_id == branch_id),
                )
                .order_by(SandboxWorkHandoff.created_at.desc())
            )
        ).scalars().all()
        return {
            "handoffs": [
                {
                    "handoff_id": str(h.id),
                    "record_origin_id": str(h.record_origin_id),
                    "origin_branch_id": str(h.origin_branch_id),
                    "receiving_branch_id": str(h.receiving_branch_id),
                    "assigned_user_id": str(h.assigned_user_id),
                    "purpose": h.purpose,
                    "status": h.status,
                    "expires_at": h.expires_at.isoformat() if h.expires_at else None,
                }
                for h in rows
            ]
        }

    @app.post("/sandbox/laboratories/{lab_id}/legacy-attributions/{record_origin_id}/resolve", name="resolve_legacy_attribution")
    async def resolve_legacy_attribution(
        lab_id: uuid.UUID,
        record_origin_id: uuid.UUID,
        body: LegacyAttributionResolveRequest,
        actor: SandboxActor = Depends(authenticated_actor),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_rls_tenant(session, lab_id)
        require_fresh_step_up(actor.step_up_at, datetime.now(timezone.utc))
        origin = (
            await session.execute(
                select(SandboxRecordOrigin)
                .where(
                    SandboxRecordOrigin.id == record_origin_id,
                    SandboxRecordOrigin.laboratory_id == lab_id,
                )
                .with_for_update()
            )
        ).scalar_one_or_none()
        if not origin:
            raise HTTPException(status_code=404, detail="Record origin not found.")
        target_branch = (
            await session.execute(
                select(SandboxBranch).where(
                    SandboxBranch.id == body.target_branch_id,
                    SandboxBranch.laboratory_id == lab_id,
                )
            )
        ).scalar_one_or_none()
        if not target_branch:
            raise HTTPException(status_code=403, detail="Target branch does not belong to this laboratory.")

        distinct_sources = {s.strip().lower() for s in body.evidence_sources if s.strip()}
        if body.conflicting_evidence or (not body.authoritative_evidence and len(distinct_sources) < 2):
            origin.attribution_state = "LEGACY_UNASSIGNED"
            session.add(
                SandboxAuditEvent(
                    event_type="LEGACY_ATTRIBUTION_UNRESOLVED",
                    actor_user_id=actor.user_id,
                    laboratory_id=lab_id,
                    branch_id=None,
                    target_ref=str(origin.id),
                    reason=body.reason.strip(),
                    details={"conflicting": body.conflicting_evidence, "sources": sorted(distinct_sources)},
                )
            )
            await session.commit()
            return {"record_origin_id": str(origin.id), "attribution_state": origin.attribution_state}

        if not body.authoritative_evidence:
            if not body.reviewer_2_id or body.reviewer_2_id == actor.user_id:
                raise HTTPException(status_code=403, detail="Two separate reviewers are required for non-authoritative legacy attribution.")

        origin.origin_branch_id = body.target_branch_id
        origin.attribution_state = "ASSIGNED"
        session.add(
            SandboxAuditEvent(
                event_type="LEGACY_ATTRIBUTION_ASSIGNED",
                actor_user_id=actor.user_id,
                laboratory_id=lab_id,
                branch_id=body.target_branch_id,
                target_ref=str(origin.id),
                reason=body.reason.strip(),
                details={"authoritative": body.authoritative_evidence, "sources": sorted(distinct_sources)},
            )
        )
        await session.commit()
        return {
            "record_origin_id": str(origin.id),
            "origin_branch_id": str(origin.origin_branch_id),
            "attribution_state": origin.attribution_state,
        }

    return app
