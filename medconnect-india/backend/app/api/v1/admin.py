"""ADMIN-001: Central Platform Administration Router (least-privilege, MFA-gated, zero raw PHI access)."""

from __future__ import annotations

import csv
import io
from typing import Literal, NoReturn
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, BaseModel, Field
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin_access import record_admin_audit, require_admin_capability
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import check_db_health, get_db, set_tenant_context
from app.models.user import User
from app.services.provider_registry import get_provider_status_summary

router = APIRouter()


class LabApplicationCreate(BaseModel):
    laboratory_id: UUID
    evidence_ref: str = Field(min_length=3, max_length=240)


class LabVerificationDecision(BaseModel):
    action: Literal["INFO_REQUESTED", "APPROVED", "REJECTED", "SUSPENDED"]
    decision_note: str = Field(min_length=5, max_length=240)


class DoctorVerificationCreate(BaseModel):
    doctor_user_id: UUID
    nmc_registration_ref: str = Field(min_length=3, max_length=96)
    qualification_ref: str | None = Field(default=None,min_length=3,max_length=160)
    evidence_ref: str | None = Field(default=None,min_length=3,max_length=160)


class DoctorVerificationDecision(BaseModel):
    action: Literal["INFO_REQUESTED", "VERIFIED", "REJECTED", "SUSPENDED"]
    decision_note: str = Field(min_length=5, max_length=240)
    review_due: AwareDatetime | None = None


class UserStatusChange(BaseModel):
    is_active: bool
    reason: str = Field(min_length=5, max_length=240)


class SupportTicketCreate(BaseModel):
    requester_role: Literal["PATIENT", "DOCTOR", "LABORATORY"]
    category: str = Field(min_length=2, max_length=48)
    priority: Literal["LOW", "NORMAL", "HIGH", "URGENT"] = "NORMAL"
    subject: str = Field(min_length=3, max_length=180)


class SupportTicketResolve(BaseModel):
    status: Literal["IN_PROGRESS", "RESOLVED", "CLOSED"]
    resolution_note: str = Field(min_length=3, max_length=500)


class PrivacyRequestCreate(BaseModel):
    request_type: Literal["ACCESS", "CORRECTION", "EXPORT", "RESTRICTION", "RETENTION_REVIEW",
                          "DUPLICATE_IDENTITY", "DELETION", "GRIEVANCE"]
    reason: str = Field(min_length=5, max_length=240)


class PrivacyRequestDecision(BaseModel):
    status: Literal["APPROVED", "COMPLETED", "REJECTED"]
    decision_note: str = Field(min_length=5, max_length=240)


class BranchApplicationCreate(BaseModel):
    laboratory_id: UUID
    branch_id: UUID
    evidence_ref: str = Field(min_length=3, max_length=240)


class BranchVerificationDecision(BaseModel):
    action: Literal["INFO_REQUESTED", "APPROVED", "REJECTED", "SUSPENDED"]
    decision_note: str = Field(min_length=5, max_length=240)


class SessionRevokeRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=240)


class AdminCapabilityGrantCreate(BaseModel):
    user_id: UUID
    capability: Literal[
        "PLATFORM_OVERVIEW",
        "LAB_VERIFICATION",
        "BRANCH_VERIFICATION",
        "DOCTOR_VERIFICATION",
        "USER_MANAGEMENT",
        "FINANCE_OVERSIGHT",
        "SUPPORT_OPERATIONS",
        "PRIVACY_GOVERNANCE",
        "SECURITY_OPERATIONS",
        "AUDIT_REVIEW",
        "SYSTEM_HEALTH",
        "FEATURE_FLAGS",
    ]
    reason: str = Field(min_length=5, max_length=240)


class AdminCapabilityRevoke(BaseModel):
    reason: str = Field(min_length=5, max_length=240)


def _csv_safe(value: object) -> str:
    """Prevents spreadsheet formula injection by prefixing leading formula triggers."""
    s = str(value if value is not None else "")
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


@router.get("/overview")
async def platform_overview(
    user: User = Depends(require_admin_capability("PLATFORM_OVERVIEW")),
    db: AsyncSession = Depends(get_db),
):
    counts = (
        (
            await db.execute(
                text(
                    """
                    SELECT
                        (SELECT count(*) FROM laboratories) AS total_laboratories,
                        (SELECT count(*) FROM laboratories WHERE is_active) AS active_laboratories,
                        (SELECT count(*) FROM admin_lab_verifications WHERE status IN ('PENDING', 'INFO_REQUESTED')) AS pending_lab_verifications,
                        (SELECT count(*) FROM users WHERE is_doctor) AS registered_doctors,
                        (SELECT count(*) FROM users WHERE is_doctor AND is_doctor_verified) AS verified_doctors,
                        (SELECT count(*) FROM admin_doctor_verifications WHERE status IN ('PENDING', 'INFO_REQUESTED')) AS pending_doctor_verifications,
                        (SELECT count(*) FROM users WHERE is_active) AS active_accounts,
                        (SELECT count(*) FROM admin_support_tickets WHERE status IN ('OPEN', 'IN_PROGRESS')) AS open_support_tickets,
                        (SELECT count(*) FROM admin_privacy_requests WHERE status IN ('PENDING','APPROVED')) AS pending_privacy_requests,
                        (SELECT count(*) FROM admin_branch_verifications WHERE status IN ('PENDING','INFO_REQUESTED')) AS pending_branch_verifications,
                        (SELECT count(*) FROM admin_doctor_verifications WHERE status='VERIFIED'
                         AND (qualification_ref IS NULL OR evidence_ref IS NULL OR review_due IS NULL
                              OR review_due<=now())) AS qualification_review_required,
                        open_cases AS unresolved_clinical_exceptions, open_corrections AS pending_report_corrections
                    FROM booking_sandbox.review_totals()
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    return {
        "counts": dict(counts),
        "professional_approval": "BLOCKED",
        "environment": settings.ENVIRONMENT,
        "infrastructure": {
            "database_connected": await check_db_health(),
            "wsl_status": "BLOCKED",
            "docker_runtime": "BLOCKED",
            "live_redis": "BLOCKED",
        },
    }


@router.get("/laboratories/applications")
async def list_lab_applications(
    user: User = Depends(require_admin_capability("LAB_VERIFICATION")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT v.id, v.laboratory_id, l.name AS laboratory_name, l.code AS laboratory_code,
                           l.is_active AS laboratory_active, v.submitted_by, v.reviewed_by,
                           v.status, v.evidence_ref, v.decision_note, v.created_at, v.updated_at
                    FROM admin_lab_verifications v
                    JOIN laboratories l ON l.id = v.laboratory_id
                    ORDER BY v.created_at DESC
                    LIMIT 100
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"applications": rows}


@router.post("/laboratories/applications")
async def submit_lab_application(
    data: LabApplicationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    lab_exists = await db.scalar(text("SELECT id FROM laboratories WHERE id = :lid"), {"lid": data.laboratory_id})
    if not lab_exists:
        raise HTTPException(404, "Laboratory not found")
    if not user.is_platform_admin:
        await set_tenant_context(db, data.laboratory_id)
        is_owner = await db.scalar(
            text(
                """
                SELECT 1
                FROM laboratory_memberships
                WHERE laboratory_id = :lid AND user_id = :uid AND role = 'LAB_ADMIN' AND is_active
                """
            ),
            {"lid": data.laboratory_id, "uid": user.id},
        )
        if not is_owner:
            raise HTTPException(403, "Only an active laboratory owner/admin may submit a verification application")
    app_id = uuid4()
    await db.execute(
        text(
            """
            INSERT INTO admin_lab_verifications (id, laboratory_id, submitted_by, status, evidence_ref)
            VALUES (:id, :lid, :uid, 'PENDING', :ev)
            """
        ),
        {"id": app_id, "lid": data.laboratory_id, "uid": user.id, "ev": data.evidence_ref.strip()},
    )
    await db.commit()
    return {"id": app_id, "status": "PENDING"}


@router.post("/laboratories/applications/{application_id}/decide")
async def decide_lab_application(
    application_id: UUID,
    data: LabVerificationDecision,
    request: Request,
    user: User = Depends(require_admin_capability("LAB_VERIFICATION")),
    db: AsyncSession = Depends(get_db),
):
    row = (
        (
            await db.execute(
                text(
                    "SELECT id, laboratory_id, submitted_by, status FROM admin_lab_verifications WHERE id = :aid FOR UPDATE"
                ),
                {"aid": application_id},
            )
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(404, "Application not found")
    if row["submitted_by"] == user.id:
        raise HTTPException(403, "Independent reviewer required")
    await db.execute(text("SELECT id FROM laboratories WHERE id=:l FOR UPDATE"),{"l":row["laboratory_id"]})
    if data.action!="SUSPENDED" and application_id!=await db.scalar(text(
        "SELECT id FROM admin_lab_verifications WHERE laboratory_id=:l ORDER BY created_at DESC,id DESC LIMIT 1"
    ),{"l":row["laboratory_id"]}):
        raise HTTPException(409,"Current laboratory application required")
    allowed_next = {
        "PENDING": {"INFO_REQUESTED", "APPROVED", "REJECTED", "SUSPENDED"},
        "INFO_REQUESTED": {"INFO_REQUESTED", "APPROVED", "REJECTED", "SUSPENDED"},
        "APPROVED": {"SUSPENDED"},
        "REJECTED": set(),
        "SUSPENDED": {"APPROVED"},
    }
    if data.action not in allowed_next.get(row["status"], set()):
        raise HTTPException(409, f"Invalid verification transition from {row['status']} to {data.action}")

    await db.execute(
        text(
            """
            UPDATE admin_lab_verifications
            SET status = :st, reviewed_by = :uid, decision_note = :note, updated_at = now()
            WHERE id = :aid
            """
        ),
        {"st": data.action, "uid": user.id, "note": data.decision_note.strip(), "aid": application_id},
    )
    if data.action in {"APPROVED", "SUSPENDED"}:
        await db.execute(
            text("UPDATE laboratories SET is_active = :active, updated_at = now() WHERE id = :lid"),
            {"active": data.action == "APPROVED", "lid": row["laboratory_id"]},
        )

    await record_admin_audit(
        db,
        actor_id=user.id,
        action=f"LAB_VERIFICATION_{data.action}",
        target_type="LABORATORY",
        target_id=str(row["laboratory_id"]),
        reason=data.decision_note.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": application_id, "status": data.action}


@router.get("/doctors/applications")
async def list_doctor_applications(
    user: User = Depends(require_admin_capability("DOCTOR_VERIFICATION")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT d.id, d.doctor_user_id, u.full_name, u.is_doctor_verified,
                           d.nmc_registration_ref, d.qualification_ref, d.evidence_ref, d.review_due,
                           d.status, d.reviewed_by, d.decision_note,
                           d.created_at, d.updated_at
                    FROM admin_doctor_verifications d
                    JOIN users u ON u.id = d.doctor_user_id
                    ORDER BY d.created_at DESC
                    LIMIT 100
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"applications": rows}


@router.post("/doctors/applications")
async def submit_doctor_application(
    data: DoctorVerificationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if data.doctor_user_id != user.id and not user.is_platform_admin:
        raise HTTPException(403, "Doctor verification application must belong to the authenticated doctor")
    is_doc = await db.scalar(text("SELECT is_doctor FROM users WHERE id = :uid AND is_active FOR UPDATE"), {"uid": data.doctor_user_id})
    if any(v is not None and len(v.strip())<3 for v in (data.nmc_registration_ref,data.qualification_ref,data.evidence_ref)):
        raise HTTPException(422,"Verification references cannot be blank")
    if not is_doc:
        raise HTTPException(404, "Doctor account not found")
    pending_dup = await db.scalar(
        text(
            """
            SELECT id FROM admin_doctor_verifications
            WHERE doctor_user_id = :duid AND status IN ('PENDING', 'INFO_REQUESTED')
            LIMIT 1
            """
        ),
        {"duid": data.doctor_user_id},
    )
    if pending_dup:
        raise HTTPException(409, "An active doctor verification application is already pending")
    app_id = uuid4()
    await db.execute(
        text(
            """
            INSERT INTO admin_doctor_verifications (id, doctor_user_id, submitted_by, nmc_registration_ref, status,
                                                    qualification_ref,evidence_ref)
            VALUES (:id, :duid, :sub, :nmc, 'PENDING',:qualification,:evidence)
            """
        ),
        {"id": app_id, "duid": data.doctor_user_id, "sub": user.id, "nmc": data.nmc_registration_ref.strip(),
         "qualification":data.qualification_ref,"evidence":data.evidence_ref},
    )
    await db.commit()
    return {"id": app_id, "status": "PENDING"}


@router.post("/doctors/applications/{application_id}/decide")
async def decide_doctor_application(
    application_id: UUID,
    data: DoctorVerificationDecision,
    request: Request,
    user: User = Depends(require_admin_capability("DOCTOR_VERIFICATION")),
    db: AsyncSession = Depends(get_db),
):
    row = (
        (
            await db.execute(
                text("SELECT id, doctor_user_id, submitted_by, status FROM admin_doctor_verifications WHERE id = :aid FOR UPDATE"),
                {"aid": application_id},
            )
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(404, "Doctor application not found")
    if user.id in (row["submitted_by"], row["doctor_user_id"]):
        raise HTTPException(403, "Independent reviewer required")
    await db.execute(text("SELECT id FROM users WHERE id=:id FOR UPDATE"),{"id":row["doctor_user_id"]})
    if data.review_due and (data.action!="VERIFIED" or data.review_due<=datetime.now(timezone.utc)):
        raise HTTPException(422,"Future review date required for scheduled verification")

    latest_id = await db.scalar(
        text(
            """
            SELECT id FROM admin_doctor_verifications
            WHERE doctor_user_id = :duid
            ORDER BY created_at DESC, id DESC
            LIMIT 1
            """
        ),
        {"duid": row["doctor_user_id"]},
    )
    if latest_id != application_id:
        raise HTTPException(409, "Stale doctor verification application; decide the latest submission")

    allowed_doc_next = {
        "PENDING": {"INFO_REQUESTED", "VERIFIED", "REJECTED", "SUSPENDED"},
        "INFO_REQUESTED": {"VERIFIED", "REJECTED", "SUSPENDED"},
        "VERIFIED": {"SUSPENDED"},
        "SUSPENDED": {"VERIFIED", "REJECTED"},
        "REJECTED": set(),
    }
    if data.action not in allowed_doc_next.get(row["status"], set()):
        raise HTTPException(409, f"Invalid doctor verification transition from {row['status']} to {data.action}")

    await db.execute(
        text(
            """
            UPDATE admin_doctor_verifications
            SET status = :st, reviewed_by = :uid, decision_note = :note, updated_at = now(),
                review_due = CASE WHEN CAST(:st AS varchar)='VERIFIED' THEN CAST(:due AS timestamptz) ELSE review_due END
            WHERE id = :aid
            """
        ),
        {"st": data.action, "uid": user.id, "note": data.decision_note.strip(), "aid": application_id,
         "due":data.review_due},
    )
    if data.action in {"VERIFIED", "SUSPENDED", "REJECTED"}:
        await db.execute(
            text("UPDATE users SET is_doctor_verified = :ver, updated_at = now() WHERE id = :duid"),
            {"ver": data.action == "VERIFIED", "duid": row["doctor_user_id"]},
        )

    await record_admin_audit(
        db,
        actor_id=user.id,
        action=f"DOCTOR_VERIFICATION_{data.action}",
        target_type="DOCTOR",
        target_id=str(row["doctor_user_id"]),
        reason=data.decision_note.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": application_id, "status": data.action}


@router.get("/users")
async def search_users(
    q: str = Query("", max_length=64),
    limit: int = Query(25, ge=1, le=50),
    user: User = Depends(require_admin_capability("USER_MANAGEMENT")),
    db: AsyncSession = Depends(get_db),
):
    pattern = f"%{q.strip()}%"
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, email, full_name, account_type, is_active, is_doctor,
                           is_doctor_verified, is_platform_admin, created_at
                    FROM users
                    WHERE (:q = '' OR email ILIKE :pat OR full_name ILIKE :pat)
                    ORDER BY created_at DESC
                    LIMIT :lim
                    """
                ),
                {"q": q.strip(), "pat": pattern, "lim": limit},
            )
        )
        .mappings()
        .all()
    )
    return {"users": rows}


async def _deny_protected_user_action(
    db: AsyncSession,
    request: Request,
    actor_id: UUID,
    target_id: UUID,
    action: Literal["ADMIN_USER_STATUS_DENIED", "ADMIN_SESSION_REVOCATION_DENIED"],
    detail: str,
) -> NoReturn:
    # Called before any mutation. Persist only the server's reason for denial.
    await record_admin_audit(
        db,
        actor_id=actor_id,
        action=action,
        target_type="USER",
        target_id=str(target_id),
        reason=detail,
        outcome="DENIED",
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    raise HTTPException(403, detail)


@router.post("/users/{target_user_id}/status")
async def update_user_status(
    target_user_id: UUID,
    data: UserStatusChange,
    request: Request,
    user: User = Depends(require_admin_capability("USER_MANAGEMENT")),
    db: AsyncSession = Depends(get_db),
):
    if target_user_id == user.id:
        await _deny_protected_user_action(
            db, request, user.id, target_user_id, "ADMIN_USER_STATUS_DENIED",
            "Administrator cannot modify own active status",
        )
    target = (
        (await db.execute(text("SELECT id, is_platform_admin FROM users WHERE id = :uid"), {"uid": target_user_id}))
        .mappings()
        .first()
    )
    if not target:
        raise HTTPException(404, "User not found")
    if target["is_platform_admin"]:
        has_sec = await db.scalar(
            text(
                """
                SELECT 1 FROM admin_role_grants
                WHERE user_id = :uid AND capability IN ('SECURITY_OPERATIONS', 'SUPER_ADMIN') AND revoked_at IS NULL
                """
            ),
            {"uid": user.id},
        )
        if not has_sec:
            await _deny_protected_user_action(
                db, request, user.id, target_user_id, "ADMIN_USER_STATUS_DENIED",
                "SECURITY_OPERATIONS capability required to modify a platform administrator",
            )
    await db.execute(
        text("UPDATE users SET is_active = :active, updated_at = now() WHERE id = :uid"),
        {"active": data.is_active, "uid": target_user_id},
    )
    if not data.is_active:
        await db.execute(
            text("UPDATE user_sessions SET is_revoked = true WHERE user_id = :uid AND NOT is_revoked"),
            {"uid": target_user_id},
        )
    await record_admin_audit(
        db,
        actor_id=user.id,
        action="USER_REINSTATED" if data.is_active else "USER_SUSPENDED",
        target_type="USER",
        target_id=str(target_user_id),
        reason=data.reason.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"user_id": target_user_id, "is_active": data.is_active}


@router.post("/users/{target_user_id}/revoke-sessions")
async def revoke_user_sessions_admin(
    target_user_id: UUID,
    data: SessionRevokeRequest,
    request: Request,
    user: User = Depends(require_admin_capability("USER_MANAGEMENT")),
    db: AsyncSession = Depends(get_db),
):
    target = (
        (await db.execute(text("SELECT id, is_platform_admin FROM users WHERE id = :uid"), {"uid": target_user_id}))
        .mappings()
        .first()
    )
    if not target:
        raise HTTPException(404, "User not found")
    if target["is_platform_admin"] and target_user_id != user.id:
        has_sec = await db.scalar(
            text(
                """
                SELECT 1 FROM admin_role_grants
                WHERE user_id = :uid AND capability IN ('SECURITY_OPERATIONS', 'SUPER_ADMIN') AND revoked_at IS NULL
                """
            ),
            {"uid": user.id},
        )
        if not has_sec:
            await _deny_protected_user_action(
                db, request, user.id, target_user_id, "ADMIN_SESSION_REVOCATION_DENIED",
                "SECURITY_OPERATIONS capability required to revoke a platform administrator session",
            )
    res = await db.execute(
        text("UPDATE user_sessions SET is_revoked = true WHERE user_id = :uid AND NOT is_revoked RETURNING id"),
        {"uid": target_user_id},
    )
    revoked_count = len(res.fetchall())
    await record_admin_audit(
        db,
        actor_id=user.id,
        action="ADMIN_USER_SESSIONS_REVOKED",
        target_type="USER",
        target_id=str(target_user_id),
        reason=data.reason.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"user_id": target_user_id, "revoked_sessions": revoked_count}


@router.get("/branches/applications")
async def list_branch_applications(
    user: User = Depends(require_admin_capability("BRANCH_VERIFICATION")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT bv.id, bv.laboratory_id, bv.branch_id, l.name AS laboratory_name,
                           bv.status, bv.evidence_ref, bv.decision_note,
                           bv.submitted_by, bv.reviewed_by, bv.created_at, bv.updated_at
                    FROM admin_branch_verifications bv
                    JOIN laboratories l ON l.id = bv.laboratory_id
                    ORDER BY bv.created_at DESC
                    LIMIT 100
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"applications": rows}


@router.post("/branches/applications")
async def submit_branch_application(
    data: BranchApplicationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, data.laboratory_id)
    is_owner = await db.scalar(
        text(
            """
            SELECT 1 FROM laboratory_memberships
            WHERE laboratory_id = :lab AND user_id = :uid AND role = 'LAB_ADMIN' AND is_active = true
            """
        ),
        {"lab": data.laboratory_id, "uid": user.id},
    )
    if not is_owner:
        raise HTTPException(403, "Active laboratory owner or admin required to submit branch verification")
    has_branch_table = await db.scalar(text("SELECT to_regclass('branch_sandbox.laboratory_branches') IS NOT NULL"))
    if has_branch_table:
        await set_tenant_context(db, data.laboratory_id)
        branch_exists = await db.scalar(
            text(
                """
                SELECT 1 FROM branch_sandbox.laboratory_branches
                WHERE id = :br AND laboratory_id = :lab
                """
            ),
            {"br": data.branch_id, "lab": data.laboratory_id},
        )
        if not branch_exists:
            raise HTTPException(404, "Branch not found for the specified laboratory")
    pending_br = await db.scalar(
        text(
            """
            SELECT id FROM admin_branch_verifications
            WHERE laboratory_id = :lab AND branch_id = :br AND status IN ('PENDING', 'INFO_REQUESTED')
            LIMIT 1
            """
        ),
        {"lab": data.laboratory_id, "br": data.branch_id},
    )
    if pending_br:
        raise HTTPException(409, "An active branch verification application is already pending")
    app_id = uuid4()
    await db.execute(
        text(
            """
            INSERT INTO admin_branch_verifications (id, laboratory_id, branch_id, submitted_by, status, evidence_ref)
            VALUES (:id, :lab, :br, :uid, 'PENDING', :ev)
            """
        ),
        {"id": app_id, "lab": data.laboratory_id, "br": data.branch_id, "uid": user.id, "ev": data.evidence_ref.strip()},
    )
    await db.commit()
    return {"id": app_id, "status": "PENDING"}


@router.post("/branches/applications/{application_id}/decide")
async def decide_branch_application(
    application_id: UUID,
    data: BranchVerificationDecision,
    request: Request,
    user: User = Depends(require_admin_capability("BRANCH_VERIFICATION")),
    db: AsyncSession = Depends(get_db),
):
    app_row = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, laboratory_id, branch_id, submitted_by, status
                    FROM admin_branch_verifications
                    WHERE id = :id
                    FOR UPDATE
                    """
                ),
                {"id": application_id},
            )
        )
        .mappings()
        .first()
    )
    if not app_row:
        raise HTTPException(404, "Branch application not found")
    if app_row["submitted_by"] == user.id:
        raise HTTPException(403, "Segregation of duties: submitter cannot decide own branch verification")
    if data.action!="SUSPENDED" and application_id!=await db.scalar(text(
        """SELECT id FROM admin_branch_verifications WHERE laboratory_id=:l AND branch_id=:b
           ORDER BY created_at DESC,id DESC LIMIT 1"""),{"l":app_row["laboratory_id"],"b":app_row["branch_id"]}):
        raise HTTPException(409,"Current branch application required")
    allowed_transitions = {
        "PENDING": {"INFO_REQUESTED", "APPROVED", "REJECTED", "SUSPENDED"},
        "INFO_REQUESTED": {"APPROVED", "REJECTED", "SUSPENDED"},
        "APPROVED": {"SUSPENDED"},
        "SUSPENDED": {"APPROVED", "REJECTED"},
        "REJECTED": set(),
    }
    if data.action not in allowed_transitions.get(app_row["status"], set()):
        raise HTTPException(409, f"Invalid branch verification transition from {app_row['status']} to {data.action}")

    await db.execute(
        text(
            """
            UPDATE admin_branch_verifications
            SET status = :status, reviewed_by = :uid, decision_note = :note, updated_at = now()
            WHERE id = :id
            """
        ),
        {"status": data.action, "uid": user.id, "note": data.decision_note.strip(), "id": application_id},
    )
    if data.action in {"APPROVED", "REJECTED", "SUSPENDED"}:
        has_branch_table = await db.scalar(text("SELECT to_regclass('branch_sandbox.laboratory_branches') IS NOT NULL"))
        if has_branch_table:
            await set_tenant_context(db, app_row["laboratory_id"])
            if data.action == "APPROVED":
                res_upd = await db.execute(
                    text(
                        """
                        UPDATE branch_sandbox.laboratory_branches
                        SET site_verified = true
                        WHERE id = :br AND laboratory_id = :lab
                        """
                    ),
                    {"br": app_row["branch_id"], "lab": app_row["laboratory_id"]},
                )
            elif data.action == "SUSPENDED":
                res_upd = await db.execute(
                    text(
                        """
                        UPDATE branch_sandbox.laboratory_branches
                        SET site_verified = false, status = 'SUSPENDED'
                        WHERE id = :br AND laboratory_id = :lab
                        """
                    ),
                    {"br": app_row["branch_id"], "lab": app_row["laboratory_id"]},
                )
            else:
                res_upd = await db.execute(
                    text(
                        """
                        UPDATE branch_sandbox.laboratory_branches
                        SET site_verified = false, status = 'INACTIVE'
                        WHERE id = :br AND laboratory_id = :lab
                        """
                    ),
                    {"br": app_row["branch_id"], "lab": app_row["laboratory_id"]},
                )
            if res_upd.rowcount != 1:
                raise HTTPException(404, "Target branch record not found for laboratory")
    await record_admin_audit(
        db,
        actor_id=user.id,
        action=f"BRANCH_VERIFICATION_{data.action}",
        target_type="BRANCH",
        target_id=str(app_row["branch_id"]),
        reason=data.decision_note.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": application_id, "status": data.action}


@router.get("/grants")
async def list_admin_grants(
    user: User = Depends(require_admin_capability("SECURITY_OPERATIONS")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT g.id, g.user_id, u.email, u.full_name, g.capability,
                           g.granted_by, g.reason, g.revoked_at, g.revoked_by, g.created_at
                    FROM admin_role_grants g
                    JOIN users u ON u.id = g.user_id
                    ORDER BY g.created_at DESC
                    LIMIT 200
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"grants": rows}


@router.post("/grants")
async def create_admin_grant(
    data: AdminCapabilityGrantCreate,
    request: Request,
    user: User = Depends(require_admin_capability("SECURITY_OPERATIONS")),
    db: AsyncSession = Depends(get_db),
):
    if data.user_id == user.id:
        await record_admin_audit(
            db,
            actor_id=user.id,
            action="ADMIN_SELF_ESCALATION_DENIED",
            target_type="USER",
            target_id=str(user.id),
            reason=f"Self-grant denied for {data.capability}",
            outcome="DENIED",
            request_id=request.headers.get("x-request-id"),
        )
        await db.commit()
        raise HTTPException(403, "Segregation of duties: cannot grant capabilities to yourself")

    target = (
        (await db.execute(text("SELECT id, is_active, is_platform_admin FROM users WHERE id = :uid"), {"uid": data.user_id}))
        .mappings()
        .first()
    )
    if not target or not target["is_active"] or not target["is_platform_admin"]:
        raise HTTPException(409, "Target user must be an active platform administrator")

    existing = await db.scalar(
        text(
            """
            SELECT id FROM admin_role_grants
            WHERE user_id = :uid AND capability = :cap AND revoked_at IS NULL
            """
        ),
        {"uid": data.user_id, "cap": data.capability},
    )
    if existing:
        return {"id": existing, "capability": data.capability, "already_active": True}

    gid = uuid4()
    await db.execute(
        text(
            """
            INSERT INTO admin_role_grants (id, user_id, capability, granted_by, reason)
            VALUES (:id, :uid, :cap, :actor, :reason)
            """
        ),
        {"id": gid, "uid": data.user_id, "cap": data.capability, "actor": user.id, "reason": data.reason.strip()},
    )
    await record_admin_audit(
        db,
        actor_id=user.id,
        action="ADMIN_CAPABILITY_GRANTED",
        target_type="USER",
        target_id=f"{data.user_id}:{data.capability}",
        reason=data.reason.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": gid, "user_id": data.user_id, "capability": data.capability}


@router.post("/grants/{grant_id}/revoke")
async def revoke_admin_grant(
    grant_id: UUID,
    data: AdminCapabilityRevoke,
    request: Request,
    user: User = Depends(require_admin_capability("SECURITY_OPERATIONS")),
    db: AsyncSession = Depends(get_db),
):
    grant = (
        (
            await db.execute(
                text("SELECT id, user_id, capability, revoked_at FROM admin_role_grants WHERE id = :gid FOR UPDATE"),
                {"gid": grant_id},
            )
        )
        .mappings()
        .first()
    )
    if not grant or grant["revoked_at"] is not None:
        raise HTTPException(404, "Active capability grant not found")
    if grant["user_id"] == user.id:
        raise HTTPException(403, "Cannot revoke your own administrative capability")
    await db.execute(
        text("UPDATE admin_role_grants SET revoked_at = now(), revoked_by = :actor WHERE id = :gid"),
        {"actor": user.id, "gid": grant_id},
    )
    await record_admin_audit(
        db,
        actor_id=user.id,
        action="ADMIN_CAPABILITY_REVOKED",
        target_type="CAPABILITY_GRANT",
        target_id=f"{grant['user_id']}:{grant['capability']}",
        reason=data.reason.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": grant_id, "revoked": True}


@router.get("/finance/overview")
async def admin_finance_overview(
    user: User = Depends(require_admin_capability("FINANCE_OVERSIGHT")),
    db: AsyncSession = Depends(get_db),
):
    # Read-only aggregate financial visibility without tenant-row mutation or payout powers.
    counts = (
        (
            await db.execute(
                text(
                    """
                    SELECT
                        (SELECT count(*) FROM laboratories WHERE is_active) AS active_laboratories,
                        (SELECT coalesce(sum(amount_minor), 0) FROM finance_payment_orders WHERE status IN ('CAPTURED', 'PARTIALLY_REFUNDED', 'REFUNDED')) AS total_captured_minor,
                        (SELECT coalesce(sum(amount_minor), 0) FROM finance_refund_requests WHERE status = 'COMPLETED') AS total_refunded_minor,
                        (SELECT count(*) FROM finance_refund_requests WHERE status IN ('REQUESTED', 'UNDER_REVIEW')) AS pending_refunds,
                        (SELECT count(*) FROM finance_settlement_batches WHERE status = 'DISCREPANCY') AS discrepancy_batches
                    """
                )
            )
        )
        .mappings()
        .one()
    )
    return {"currency": "INR", "aggregates": dict(counts)}


@router.get("/support/tickets")
async def list_support_tickets(
    user: User = Depends(require_admin_capability("SUPPORT_OPERATIONS")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, requester_user_id, requester_role, category, priority,
                           subject, status, assigned_to, resolution_note, created_at, updated_at
                    FROM admin_support_tickets
                    ORDER BY created_at DESC
                    LIMIT 100
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"tickets": rows}


@router.post("/support/tickets")
async def create_support_ticket(
    data: SupportTicketCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if data.requester_role == "DOCTOR" and not user.is_doctor:
        raise HTTPException(403, "Authenticated account is not a registered doctor")
    if data.requester_role == "LABORATORY":
        has_lab = await db.scalar(
            text("SELECT 1 FROM laboratory_memberships WHERE user_id = :uid AND is_active LIMIT 1"),
            {"uid": user.id},
        )
        if not has_lab:
            raise HTTPException(403, "Authenticated account has no active laboratory membership")
    derived_role = data.requester_role if data.requester_role in {"DOCTOR", "LABORATORY"} else "PATIENT"
    tid = uuid4()
    await db.execute(
        text(
            """
            INSERT INTO admin_support_tickets (id, requester_user_id, requester_role, category, priority, subject, status)
            VALUES (:id, :uid, :role, :cat, :prio, :subj, 'OPEN')
            """
        ),
        {
            "id": tid,
            "uid": user.id,
            "role": derived_role,
            "cat": data.category.strip(),
            "prio": data.priority,
            "subj": data.subject.strip(),
        },
    )
    await db.commit()
    return {"id": tid, "status": "OPEN", "requester_role": derived_role}


@router.get("/support/my-tickets")
async def my_support_tickets(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, requester_role, category, priority, subject, status, resolution_note, created_at, updated_at
                    FROM admin_support_tickets
                    WHERE requester_user_id = :uid
                    ORDER BY created_at DESC
                    LIMIT 50
                    """
                ),
                {"uid": user.id},
            )
        )
        .mappings()
        .all()
    )
    return {"tickets": rows}


@router.post("/support/tickets/{ticket_id}/resolve")
async def resolve_support_ticket(
    ticket_id: UUID,
    data: SupportTicketResolve,
    request: Request,
    user: User = Depends(require_admin_capability("SUPPORT_OPERATIONS")),
    db: AsyncSession = Depends(get_db),
):
    updated = await db.scalar(
        text(
            """
            UPDATE admin_support_tickets
            SET status = :st, assigned_to = :uid, resolution_note = :note, updated_at = now()
            WHERE id = :tid
            RETURNING id
            """
        ),
        {"st": data.status, "uid": user.id, "note": data.resolution_note.strip(), "tid": ticket_id},
    )
    if not updated:
        raise HTTPException(404, "Support ticket not found")
    await record_admin_audit(
        db,
        actor_id=user.id,
        action=f"SUPPORT_TICKET_{data.status}",
        target_type="SUPPORT_TICKET",
        target_id=str(ticket_id),
        reason=data.resolution_note.strip(),
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": ticket_id, "status": data.status}


@router.get("/privacy/requests")
async def list_privacy_requests(
    user: User = Depends(require_admin_capability("PRIVACY_GOVERNANCE")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, subject_user_id, request_type, reason, status,
                           reviewed_by, decision_note, created_at, updated_at
                    FROM admin_privacy_requests
                    ORDER BY created_at DESC
                    LIMIT 100
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"requests": rows}


@router.get("/privacy/my-requests")
async def list_my_privacy_requests(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, request_type, reason, status, decision_note, created_at, updated_at
                    FROM admin_privacy_requests
                    WHERE subject_user_id = :uid
                    ORDER BY created_at DESC
                    LIMIT 50
                    """
                ),
                {"uid": user.id},
            )
        )
        .mappings()
        .all()
    )
    return {"requests": rows}


@router.post("/privacy/requests")
async def submit_privacy_request(
    data: PrivacyRequestCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pid = uuid4()
    if len(data.reason.strip())<5:
        raise HTTPException(422,"Provide a reason without clinical content")
    await db.execute(
        text(
            """
            INSERT INTO admin_privacy_requests (id, subject_user_id, request_type, reason, status)
            VALUES (:id, :uid, :rtype, :reason, 'PENDING')
            """
        ),
        {"id": pid, "uid": user.id, "rtype": data.request_type, "reason": data.reason.strip()},
    )
    await record_admin_audit(db,actor_id=user.id,action="PRIVACY_REQUEST_CREATED",
        target_type="PRIVACY_REQUEST",target_id=str(pid),reason=data.request_type)
    await db.commit()
    return {"id": pid, "status": "PENDING"}


@router.post("/privacy/requests/{request_id}/decide")
async def decide_privacy_request(
    request_id: UUID,
    data: PrivacyRequestDecision,
    request: Request,
    user: User = Depends(require_admin_capability("PRIVACY_GOVERNANCE")),
    db: AsyncSession = Depends(get_db),
):
    current = (await db.execute(text("""SELECT subject_user_id,status FROM admin_privacy_requests
        WHERE id=:rid FOR UPDATE"""),{"rid":request_id})).first()
    if not current:
        raise HTTPException(404, "Privacy request not found")
    if current.subject_user_id == user.id:
        raise HTTPException(403, "Cannot review own privacy request")
    if len(data.decision_note.strip())<5:
        raise HTTPException(422,"Document the independent review")
    if data.status not in {"PENDING":{"APPROVED","REJECTED"},"APPROVED":{"COMPLETED","REJECTED"}}.get(current.status,set()):
        raise HTTPException(409,"Stale or terminal privacy decision")
    await db.execute(
        text(
            """
            UPDATE admin_privacy_requests
            SET status = :st, reviewed_by = :uid, decision_note = :note, updated_at = now()
            WHERE id = :rid
            """
        ),
        {"st": data.status, "uid": user.id, "note": data.decision_note.strip(), "rid": request_id},
    )
    await record_admin_audit(
        db,
        actor_id=user.id,
        action=f"PRIVACY_REQUEST_{data.status}",
        target_type="PRIVACY_REQUEST",
        target_id=str(request_id),
        reason="Independent privacy review recorded",
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return {"id": request_id, "status": data.status}


@router.get("/security/events")
async def security_events_summary(
    user: User = Depends(require_admin_capability("SECURITY_OPERATIONS")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, event_type, user_id, created_at
                    FROM audit_events
                    WHERE event_type IN (
                        'LOGIN_FAILED', 'DOCTOR_STEP_UP_DENIED', 'SESSION_REVOKED',
                        'PAYMENT_ORDER_CREATED', 'REFUND_REQUESTED', 'REFUND_COMPLETED'
                    )
                    ORDER BY created_at DESC
                    LIMIT 100
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"events": rows}


@router.get("/audit")
async def list_admin_audit(
    user: User = Depends(require_admin_capability("AUDIT_REVIEW")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, actor_id, action, target_type, target_id, reason, outcome, request_id, created_at
                    FROM admin_audit_logs
                    ORDER BY created_at DESC
                    LIMIT 200
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    return {"entries": rows}


@router.get("/system/health")
async def admin_system_health(
    user: User = Depends(require_admin_capability("SYSTEM_HEALTH")),
    db: AsyncSession = Depends(get_db),
):
    rev = await db.scalar(text("SELECT version_num FROM alembic_version LIMIT 1"))
    queue_backlog = 0
    queue_retries = 0
    dead_letter = 0
    has_outbox = await db.scalar(text("SELECT to_regclass('mobile_notice.outbox') IS NOT NULL"))
    if has_outbox:
        try:
            async with db.begin_nested():
                qrow = (
                    await db.execute(
                        text(
                            """
                            SELECT
                                count(*) FILTER (WHERE state IN ('QUEUED', 'PROCESSING')) AS backlog,
                                coalesce(sum(runs), 0) AS retries,
                                count(*) FILTER (WHERE state = 'DEAD_LETTER') AS dead_letters
                            FROM mobile_notice.outbox
                            """
                        )
                    )
                ).mappings().first()
                if qrow:
                    queue_backlog = int(qrow["backlog"] or 0)
                    queue_retries = int(qrow["retries"] or 0)
                    dead_letter = int(qrow["dead_letters"] or 0)
        except Exception:
            from app.core.logging import logger

            logger.debug("Outbox queue metrics unavailable for admin health view")
    return {
        "fastapi": "healthy",
        "database_connected": await check_db_health(),
        "alembic_revision": rev,
        "providers": [
            {
                "category": p.category,
                "mode": p.mode,
                "configured": p.configured,
                "live_enabled": p.live_enabled,
                "connectivity_ok": p.connectivity_ok,
                "auth_ok": p.auth_ok,
                "last_success_at": p.last_success_at,
                "last_failure_at": p.last_failure_at,
                "last_error_code": p.last_error_code,
                "queue_backlog": p.queue_backlog,
                "retry_count": p.retry_count,
                "dead_letter_count": p.dead_letter_count,
                "synthetic_accepted": p.synthetic_accepted,
                "live_accepted": p.live_accepted,
            }
            for p in get_provider_status_summary(
                queue_backlog=queue_backlog,
                queue_retries=queue_retries,
                dead_letter_count=dead_letter,
            )
        ],
        "blocked_infrastructure": {
            "wsl": "BLOCKED",
            "docker_runtime": "BLOCKED",
            "live_redis": "BLOCKED",
        },
    }


@router.get("/export/summary.csv")
async def export_admin_summary_csv(
    request: Request,
    user: User = Depends(require_admin_capability("AUDIT_REVIEW")),
    db: AsyncSession = Depends(get_db),
):
    labs = (
        (
            await db.execute(
                text("SELECT id, name, code, is_active, created_at FROM laboratories ORDER BY created_at DESC LIMIT 200")
            )
        )
        .mappings()
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "name", "code", "is_active", "created_at"])
    for lab in labs:
        writer.writerow([
            _csv_safe(lab["id"]),
            _csv_safe(lab["name"]),
            _csv_safe(lab["code"]),
            _csv_safe(lab["is_active"]),
            _csv_safe(lab["created_at"]),
        ])
    await record_admin_audit(
        db,
        actor_id=user.id,
        action="ADMIN_CSV_EXPORT",
        target_type="LABORATORIES",
        target_id="summary.csv",
        reason="Authorized operational summary export",
        request_id=request.headers.get("x-request-id"),
    )
    await db.commit()
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=admin-summary.csv", "Cache-Control": "no-store"},
    )
