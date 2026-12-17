"""Staff views in the isolated LAB-002 application. No production router."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.routing import APIRoute
from sqlalchemy import text

from app.api.doctor_access import assurance
from app.api.v1 import patients
from app.branch_sandbox.app import create_branch_sandbox_app
from app.branch_sandbox.integration import allowed
from app.core.database import AsyncSessionLocal
from app.core.rate_limit import check_rate_limit
from app.services.audit import record_audit_event
from .app import Actor, BASE, DB, actor, govern
from .scheduling import rows

router = APIRouter(prefix="/lab-booking", tags=["Staff access"])


async def require_staff_factor(request, db, user, lab):
    # This is additional to D7 password reauthentication, named tasks,
    # professional credentials and session-bound workstation attestation.
    valid = await db.scalar(text("""SELECT true FROM laboratory_memberships m
        JOIN laboratories l ON l.id=m.laboratory_id WHERE l.id=:lab AND m.user_id=:u
        AND l.is_active AND m.is_active"""), {"lab": lab, "u": user.id})
    if not valid or not (await assurance(db, user, request.state.session_id))["verified"]:
        await record_audit_event(db, "LAB_STAFF_ACCESS_DENIED", user_id=user.id,
                                 laboratory_id=lab if valid else None)
        await db.commit()
        raise HTTPException(403, "Active staff membership and MFA required",
                            headers={"X-Aarogen-Step-Up": "required"} if valid else None)


@router.get("/labs/{lab}/workspaces")
async def workspaces(lab: UUID, user: Actor, db: DB, offset: int = Query(0, ge=0, le=100000)):
    # An owner may also have a distinct, explicitly delegated branch assignment.
    found = await rows(db, """
        SELECT s.id AS site,s.display_name AS branch,s.code,s.status,s.site_verified,
          m.role AS membership,
          (m.role='LAB_ADMIN' AND branch_sandbox.allowed(s.id,'OWNER',NULL)) AS owner,
          branch_sandbox.allowed(s.id,'WORKLIST',NULL) AS assigned,
          branch_sandbox.allowed(s.id,'BRANCH_PROFILE',NULL) AS profile,
          branch_sandbox.allowed(s.id,'ROSTER_ROUTINE',NULL) AS roster,
          branch_sandbox.allowed(s.id,'WORK_DISPATCH',NULL) AS dispatch,
          branch_sandbox.allowed(s.id,'VOID',NULL) AS branch_admin
        FROM branch_sandbox.laboratory_branches s JOIN laboratory_memberships m ON m.laboratory_id=s.laboratory_id
        WHERE s.laboratory_id=:lab AND m.user_id=:u AND m.is_active AND
        ((m.role='LAB_ADMIN' AND branch_sandbox.allowed(s.id,'OWNER',NULL))
         OR branch_sandbox.allowed(s.id,'WORKLIST',NULL))
        ORDER BY s.display_name,s.id LIMIT 50 OFFSET :offset""", lab=lab, u=user.id, offset=offset)
    await record_audit_event(db, "LAB_WORKSPACES_VIEWED", user_id=user.id, laboratory_id=lab)
    await db.commit()
    return found


@router.get(BASE + "/operations")
async def operations(lab: UUID, site: UUID, user: Actor, db: DB):
    owner = await allowed(db, site, "OWNER")
    admin = await allowed(db, site, "VOID")
    if not (owner or admin):
        raise HTTPException(403, "Branch administration unavailable")
    response = {}
    response["corrections"] = await rows(db,"""SELECT stage,count(*) AS total FROM
         (SELECT DISTINCT ON(request_id) stage FROM booking_sandbox.correction_inbox
          WHERE lab=:l AND site=:s ORDER BY request_id,revision DESC) current GROUP BY stage ORDER BY stage""",
         l=lab,s=site)
    if owner or await allowed(db, site, "ROSTER_ROUTINE"):
        response["staff"] = await rows(db, """
            SELECT b.id,b.user_id,u.full_name,b.approved_role,b.status,b.ends_at,
              (m.is_active AND u.is_active AND b.revoked_at IS NULL AND b.status='ACTIVE'
               AND b.starts_at<=now() AND (b.ends_at IS NULL OR b.ends_at>now())
               AND b.approved_role=CASE WHEN m.role='LAB_ADMIN' THEN 'BRANCH_ADMIN' ELSE m.role END) AS current
            FROM branch_sandbox.branch_memberships b JOIN users u ON b.user_id=u.id
            JOIN laboratory_memberships m ON (m.user_id,m.laboratory_id)=(b.user_id,b.laboratory_id)
            WHERE b.laboratory_id=:lab AND b.branch_id=:site
            ORDER BY b.starts_at DESC,b.id LIMIT 100""", lab=lab, site=site)
    response["invoices"] = await rows(db, """
        SELECT id,status,revision,total_amount,paid_amount FROM branch_sandbox.branch_invoices
        WHERE laboratory_id=:lab AND branch_id=:site ORDER BY id LIMIT 50""", lab=lab, site=site)
    if await allowed(db, site, "WORK_DISPATCH"):
        response["handoffs"] = await rows(db, """
            SELECT h.id,h.status,h.purpose,h.expires_at,h.receiving_branch_id,h.sending_branch_id
            FROM branch_sandbox.branch_work_handoffs h WHERE h.laboratory_id=:lab AND
            (h.receiving_branch_id=:site OR h.sending_branch_id=:site)
            ORDER BY h.expires_at DESC,h.id LIMIT 50""", lab=lab, site=site)
    await record_audit_event(db, "LAB_OPERATIONS_VIEWED", user_id=user.id, laboratory_id=lab,
                             details={"branch": site})
    await db.commit()
    return response


@router.get(BASE + "/review-tasks")
async def review_tasks(lab: UUID, site: UUID, user: Actor, db: DB):
    # Scheduling metadata only. Clinical case details remain behind SIGN.
    await govern(db, site, "WORKLIST")
    tasks = await rows(db, """
        SELECT h.id,h.expires_at,h.status,h.purpose,
          (SELECT i.stage FROM booking_sandbox.correction_inbox i
           JOIN branch_sandbox.branch_record_origins g ON g.record_id=i.family AND g.laboratory_id=i.lab
           WHERE i.site=:site AND i.lab=:lab AND g.id=h.record_origin_id AND g.record_type='ORDER'
           ORDER BY i.at DESC,i.revision DESC LIMIT 1) AS correction_stage
        FROM branch_sandbox.branch_work_handoffs h
        JOIN branch_sandbox.pathologist_assignments p ON (p.id,p.laboratory_id,p.branch_id,p.user_id)
         =(h.professional_term_id,h.laboratory_id,h.receiving_branch_id,h.assigned_user_id)
        JOIN laboratory_memberships m ON (m.laboratory_id,m.user_id)=(p.laboratory_id,p.user_id)
        WHERE h.laboratory_id=:lab AND h.receiving_branch_id=:site AND h.assigned_user_id=:u
        AND m.is_active AND m.role='PATHOLOGIST' AND h.purpose='VERIFY' AND h.status='ACCEPTED'
        AND h.expires_at>now() AND p.revoked_at IS NULL AND p.starts_at<=now()
        AND (p.ends_at IS NULL OR p.ends_at>now()) AND p.credential_valid_until>now()
        ORDER BY h.expires_at,h.id LIMIT 50""", lab=lab, site=site, u=user.id)
    await record_audit_event(db, "LAB_REVIEW_TASKS_VIEWED", user_id=user.id, laboratory_id=lab,
                             details={"branch": site})
    await db.commit()
    return tasks


@router.post(BASE + "/resolve-card")
async def resolve_card(lab: UUID, site: UUID, request: Request, data: patients.QRResolveRequest,
                       user: Actor, db: DB):
    await govern(db, site, "PAY")
    limit = await check_rate_limit(f"staff-card-{user.id}", 20, 60, session=db,
                                   fail_closed_on_redis_outage=True)
    if not limit.allowed:
        await db.commit()
        raise HTTPException(429, "Try again later")
    try:
        response = await patients.resolve_patient_qr(request, data, user, db)
    except HTTPException as exc:
        await record_audit_event(db, "LAB_CARD_RESOLUTION_DENIED", user.id, lab, details={"branch": site})
        await db.commit()
        raise HTTPException(404, "Card unavailable") from exc
    return response


def install_staff(app):
    app.include_router(router, prefix="/api/v1")
    # Reuse only approved BRANCH operations. actor runs before the existing
    # authenticated_actor, setting the tenant and taking the same advisory lock.
    branch = create_branch_sandbox_app(AsyncSessionLocal)
    operations_allowed = {"create_branch", "assign_branch_staff", "revoke_branch_staff",
                          "void_unpaid_invoice"}
    for route in branch.routes:
        if isinstance(route, APIRoute) and route.name in operations_allowed:
            app.add_api_route("/api/v1/lab-booking" + route.path, route.endpoint,
                              name=route.name, methods=["POST"], status_code=route.status_code,
                              dependencies=[Depends(actor), Depends(validate_operation)])


async def validate_operation(request: Request):
    data = await request.json() if await request.body() else {}
    if not isinstance(data, dict):
        raise HTTPException(422, "Invalid operation")
    if request.scope["route"].name == "create_branch" and data.get("site_verified") is not False:
        raise HTTPException(403, "Independent site verification required")
