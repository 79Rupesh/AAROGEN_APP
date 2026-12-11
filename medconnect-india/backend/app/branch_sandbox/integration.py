"""AUTH-004 adapter. Only the standalone sandbox factory imports this module."""

import uuid
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, SecretStr
from sqlalchemy import event, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import verify_password
from app.models.user import User
from .models import SandboxAssurance, SandboxAuditEvent, SandboxStepUp
from .policy import require_fresh_step_up


class SandboxActor(BaseModel):
    user_id: uuid.UUID
    is_platform_reviewer: bool = False
    step_up_at: datetime | None = None


def deny():
    raise HTTPException(403, "Access denied")


def identifier(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        raise HTTPException(422, "Invalid identifier") from None


async def allowed(db, site, operation, resource=None):
    return await db.scalar(
        text("SELECT branch_sandbox.allowed(:site,:op,:resource)"),
        {"site": site, "op": operation, "resource": resource},
    )


async def active_member(db, lab, target, role):
    return await db.scalar(
        text("""SELECT true FROM laboratory_memberships m JOIN users u ON u.id=m.user_id
        WHERE m.laboratory_id=:lab AND m.user_id=:target AND m.role=:role AND m.is_active AND u.is_active"""),
        {
            "lab": lab,
            "target": target,
            "role": "LAB_ADMIN" if role == "BRANCH_ADMIN" else role,
        },
    )


async def authenticated_actor(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    lab = identifier(request.path_params["lab_id"])
    site = (
        identifier(request.path_params["branch_id"])
        if "branch_id" in request.path_params
        else None
    )
    sid = request.state.session_id
    request.state.authenticated_user = user.id
    if any(key.startswith("x-sandbox-") for key in request.headers):
        deny()
    await db.execute(
        text(
            "SELECT set_config('app.actor_id', :actor,true),set_config('app.session_id',:sid,true)"
        ),
        {"actor": str(user.id), "sid": str(sid)},
    )
    # A lab-wide lock in the factory orders concurrent branch mutations before authentication.
    if not await db.scalar(
        text("SELECT is_active FROM laboratories WHERE id=:lab"), {"lab": lab}
    ):
        deny()
    if site is not None and not await db.scalar(
        text(
            "SELECT true FROM branch_sandbox.laboratory_branches WHERE laboratory_id=:lab AND id=:site"
        ),
        {"lab": lab, "site": site},
    ):
        deny()
    route = request.scope["route"].name
    if request.query_params:
        raise HTTPException(422, "Unsupported filters")
    assurance = await db.scalar(
        select(SandboxStepUp.confirmed_at).where(
            SandboxStepUp.laboratory_id == lab, SandboxStepUp.session_id == sid
        )
    )
    now = datetime.now(timezone.utc)
    if request.method != "GET":
        require_fresh_step_up(assurance, now)
        # Existing session/lab revocations performed outside the sandbox take conflicting
        # row locks. Re-check under the locks before any privileged operation can commit.
        if not await db.scalar(
            text("""SELECT true FROM user_sessions s JOIN users u ON u.id=s.user_id
            JOIN laboratories l ON l.id=:lab WHERE s.id=:sid AND u.id=:user AND l.is_active AND u.is_active
            AND NOT s.is_revoked AND s.expires_at>clock_timestamp() FOR SHARE OF s,u,l"""),
            {"lab": lab, "sid": sid, "user": user.id},
        ):
            deny()
        await db.execute(
            text("""SELECT id FROM laboratory_memberships WHERE laboratory_id=:lab AND user_id=:user
            FOR SHARE"""),
            {"lab": lab, "user": user.id},
        )
    body = await request.json() if await request.body() else {}
    if not isinstance(body, dict):
        raise HTTPException(422, "Invalid body")

    async def evidence(kind, who, reference):
        return await db.scalar(
            select(SandboxAssurance).where(
                SandboxAssurance.laboratory_id == lab,
                SandboxAssurance.user_id == who,
                SandboxAssurance.kind == kind,
                SandboxAssurance.reference_id == reference,
                SandboxAssurance.expires_at > now,
            )
        )

    reviewer = bool(
        user.is_platform_admin and await evidence("OWNERSHIP_REVIEWER", user.id, lab)
    )
    owner = await allowed(db, None, "OWNER")
    request.state.trusted_lab = bool(
        owner
        or reviewer
        or any(
            member.laboratory_id == lab and member.is_active
            for member in user.memberships
        )
    )
    owner_routes = {
        "create_branch",
        "activate_branch",
        "deactivate_branch",
        "verify_branch_site",
        "grant_admin_mandate",
        "assign_pathologist",
        "revoke_pathologist_assignment",
        "revoke_branch_staff",
        "owner_operations_summary",
    }
    staff_ops = {
        "get_branch_worklist": "WORKLIST",
        "void_unpaid_invoice": "VOID",
        "receive_invoice_payment": "PAY",
        "create_work_handoff": "WORK_DISPATCH",
        "acknowledge_work_handoff": "WORK_DISPATCH",
        "sign_branch_case": "SIGN",
    }
    if route == "branch_access_decision":
        op = request.path_params["operation"]
        resource = request.path_params.get("resource")
        if not await allowed(db, site, op, identifier(resource) if resource else None):
            deny()
    elif route in owner_routes:
        if not owner:
            deny()
    elif route in {"list_branches", "list_assigned_branches"}:
        if not request.state.trusted_lab:
            deny()
    elif route == "update_branch":
        if not owner and not await allowed(db, site, "BRANCH_PROFILE"):
            deny()
    elif route == "branch_audit_history":
        if not owner and not await allowed(db, site, "VOID"):
            deny()
    elif route == "list_branch_handoffs":
        if not owner and not await allowed(db, site, "WORKLIST"):
            deny()
    elif route == "resolve_legacy_attribution":
        if not owner and not reviewer and not await evidence(
            "RECORDS_REVIEWER", user.id, identifier(request.path_params["record_origin_id"])
        ):
            deny()
    elif route in staff_ops:
        case = identifier(body.get("case_id")) if route == "sign_branch_case" else None
        if not await allowed(db, site, staff_ops[route], case):
            deny()
    elif route == "assign_branch_staff":
        if not owner and (
            body.get("approved_role") == "BRANCH_ADMIN"
            or not await allowed(db, site, "ROSTER_ROUTINE")
        ):
            deny()
    elif route == "decide_legacy_ownership_review":
        if not await evidence(
            "RECORDS_REVIEWER", user.id, identifier(request.path_params["review_id"])
        ) or not any(m.laboratory_id == lab and m.is_active for m in user.memberships):
            deny()
    elif route == "verify_first_owner":
        if not reviewer or not await evidence(
            "OWNER_CANDIDATE", identifier(body.get("candidate_user_id")), lab
        ):
            deny()
    elif route == "request_ownership_transfer":
        if not (reviewer if body.get("mode") == "RECOVERY_UNAVAILABLE" else owner):
            deny()
    elif route == "decide_ownership_transfer":
        pending = (
            (
                await db.execute(
                    text("""SELECT tr.incoming_user_id,t.user_id AS outgoing FROM branch_sandbox.ownership_transfers tr
            JOIN branch_sandbox.owner_tenures t ON (t.laboratory_id,t.id)=(tr.laboratory_id,tr.from_tenure_id)
            WHERE tr.laboratory_id=:lab AND tr.id=:id AND t.is_active AND t.is_verified AND NOT t.disputed"""),
                    {"lab": lab, "id": identifier(request.path_params["transfer_id"])},
                )
            )
            .mappings()
            .first()
        )
        if not pending or not (
            user.id == pending["incoming_user_id"]
            if body.get("action") == "ACCEPT"
            else reviewer and user.id not in pending.values()
        ):
            deny()
    elif route in {"enroll_sandbox_signing_key", "revoke_sandbox_signing_key"}:
        if not await active_member(db, lab, user.id, "PATHOLOGIST"):
            deny()
        if route == "enroll_sandbox_signing_key" and not await db.scalar(
            text("""SELECT true FROM public.pathologist_signing_keys
            WHERE user_id=:actor AND laboratory_id=:lab AND public_key_hex=:key AND status='ACTIVE' AND revoked_at IS NULL"""),
            {"lab": lab, "actor": user.id, "key": body.get("public_key_hex")},
        ):
            deny()
    else:
        deny()
    if route in {"assign_branch_staff", "activate_branch", "assign_pathologist"}:
        role = {
            "activate_branch": "LAB_ADMIN",
            "assign_pathologist": "PATHOLOGIST",
        }.get(route, body.get("approved_role"))
        target = identifier(
            body.get("staged_admin_user_id")
            if route == "activate_branch"
            else body.get("user_id")
        )
        if target == user.id or not await active_member(db, lab, target, role):
            deny()
        if route == "assign_pathologist":
            verifier = identifier(body.get("credential_verifier_id"))
            attested = await evidence("CREDENTIAL", verifier, target)
            if not attested or verifier in (user.id, target):
                deny()
            try:
                until = datetime.fromisoformat(body["credential_valid_until"])
                if until > attested.expires_at:
                    deny()
            except (TypeError, KeyError, ValueError):
                raise HTTPException(422, "Invalid credential expiry") from None
    if route == "create_work_handoff":
        valid = await db.scalar(
            text("""SELECT true FROM branch_sandbox.branch_record_origins o
            WHERE o.id=:origin AND o.laboratory_id=:lab AND o.origin_branch_id=:site AND o.attribution_state='ASSIGNED'"""),
            {
                "origin": identifier(body.get("record_origin_id")),
                "lab": lab,
                "site": site,
            },
        )
        if not valid:
            deny()
        destination = identifier(body.get("receiving_branch_id"))
        recipient = identifier(body.get("assigned_user_id"))
        current = await db.scalar(
            text("""SELECT true FROM laboratory_memberships m JOIN users u ON u.id=m.user_id
            WHERE m.user_id=:target AND m.laboratory_id=:lab AND m.is_active AND u.is_active AND (
            EXISTS (SELECT FROM branch_sandbox.branch_memberships b WHERE b.user_id=m.user_id AND b.laboratory_id=m.laboratory_id
              AND b.branch_id=:site AND b.approved_role=CASE WHEN m.role='LAB_ADMIN' THEN 'BRANCH_ADMIN' ELSE m.role END
              AND b.status='ACTIVE' AND b.revoked_at IS NULL AND b.starts_at<=now() AND (b.ends_at IS NULL OR b.ends_at>now()))
            OR (m.role='PATHOLOGIST' AND EXISTS (SELECT FROM branch_sandbox.pathologist_assignments p
              WHERE p.user_id=m.user_id AND p.laboratory_id=m.laboratory_id AND p.branch_id=:site AND p.revoked_at IS NULL
              AND p.starts_at<=now() AND p.credential_valid_until>now() AND (p.ends_at IS NULL OR p.ends_at>now()))))"""),
            {"site": destination, "target": recipient, "lab": lab},
        )
        if not current:
            deny()
    if route == "sign_branch_case":
        key = await db.scalar(
            text("""SELECT k.public_key_hex FROM branch_sandbox.pathologist_signing_keys k
            JOIN public.pathologist_signing_keys p ON (p.user_id,p.laboratory_id,p.public_key_hex)=(k.user_id,k.laboratory_id,k.public_key_hex)
            WHERE k.user_id=:user AND k.laboratory_id=:lab AND k.is_active AND p.status='ACTIVE' AND p.revoked_at IS NULL"""),
            {"user": user.id, "lab": lab},
        )
        if not key:
            deny()
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
                bytes.fromhex(body["signature_hex"]),
                f"aarogen-sandbox-report:v1:{lab}:{site}:{case}:{body['content_hash']}".encode(),
            )
        except (InvalidSignature, ValueError, KeyError, TypeError):
            deny()
    if request.method != "GET":
        # Several inherited BRANCH-002 handlers flush their primary row before commit.
        # Record one operation audit even for transitions without a specialized event.
        seen_audit = False

        def observe(session, flush_context, instances):
            nonlocal seen_audit
            seen_audit |= any(isinstance(obj, SandboxAuditEvent) for obj in session.new)

        def audit_commit(session):
            if not seen_audit and not any(
                isinstance(obj, SandboxAuditEvent) for obj in session.new
            ):
                session.add(
                    SandboxAuditEvent(
                        laboratory_id=lab,
                        branch_id=site,
                        actor_user_id=user.id,
                        event_type="BRANCH_OPERATION_COMMITTED",
                        target_ref=route,
                        reason="Authorized " + route,
                        details={
                            "operation": route,
                            "request_id": str(body.get("request_uuid") or uuid.uuid4()),
                        },
                    )
                )

        event.listen(db.sync_session, "before_flush", observe)
        event.listen(db.sync_session, "before_commit", audit_commit, once=True)
    return SandboxActor(
        user_id=user.id, is_platform_reviewer=reviewer, step_up_at=assurance
    )


class Confirmation(BaseModel):
    password: SecretStr


async def confirm_session(
    lab_id: uuid.UUID,
    body: Confirmation,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if any(
        key.startswith("x-sandbox-") for key in request.headers
    ) or not verify_password(body.password.get_secret_value(), user.password_hash):
        deny()
    sid = request.state.session_id
    await db.execute(text("""SELECT set_config('app.session_id',:sid,true),set_config('app.actor_id',:actor,true)"""),
                     {"sid":str(sid),"actor":str(user.id)})
    related = await db.scalar(text("""SELECT true FROM laboratories l WHERE l.id=:lab AND l.is_active AND (
        EXISTS (SELECT FROM laboratory_memberships m WHERE m.user_id=:actor AND m.laboratory_id=l.id AND m.is_active)
        OR branch_sandbox.allowed(NULL,'OWNER',NULL)
        OR EXISTS (SELECT FROM branch_sandbox.ownership_transfers t WHERE t.laboratory_id=l.id
          AND t.incoming_user_id=:actor AND t.state='PENDING')
        OR (:platform AND EXISTS (SELECT FROM branch_sandbox.authorization_evidence e WHERE e.laboratory_id=l.id
          AND e.user_id=:actor AND e.reference_id=l.id AND e.kind='OWNERSHIP_REVIEWER' AND e.expires_at>clock_timestamp())))"""),
        {"lab":lab_id,"actor":user.id,"platform":user.is_platform_admin})
    if not related:
        deny()
    request.state.authenticated_user=user.id
    request.state.trusted_lab=True
    await db.execute(
        text("""INSERT INTO branch_sandbox.session_confirmations(laboratory_id,session_id,confirmed_at)
        VALUES (:lab,:sid,clock_timestamp()) ON CONFLICT(laboratory_id,session_id) DO UPDATE SET confirmed_at=excluded.confirmed_at"""),
        {"lab": lab_id, "sid": sid},
    )
    db.add(SandboxAuditEvent(laboratory_id=lab_id,actor_user_id=user.id,event_type="SESSION_CONFIRMED",
                             target_ref="current_session",reason="Password reauthentication",details={}))
    await db.commit()
    return {"valid_seconds": 300}
