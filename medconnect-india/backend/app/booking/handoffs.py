"""Named work dispatch through live D3 mandates and D4 professional terms."""
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, HTTPException
from pydantic import AwareDatetime
from app.services.audit import record_audit_event
from .app import Actor,BASE,DB,govern
from .contracts import Input
from .scheduling import one

router=APIRouter(prefix="/lab-booking"+BASE+"/handoffs",tags=["Clinical work dispatch"])


class Dispatch(Input):
    order:UUID
    receiving_site:UUID
    worker:UUID
    purpose:Literal["PROCESS","VERIFY"]
    expires:AwareDatetime


@router.post("",status_code=201)
async def propose(lab:UUID,site:UUID,data:Dispatch,user:Actor,db:DB):
    await govern(db,site,"WORK_DISPATCH",privileged=True)
    origin=await one(db,"""SELECT id FROM branch_sandbox.branch_record_origins WHERE laboratory_id=:lab
        AND origin_branch_id=:site AND record_id=:o AND record_type='ORDER' AND attribution_state='ASSIGNED'
        AND booking_sandbox.eligible(:lab,:site) AND booking_sandbox.eligible(:lab,:dest)""",
        lab=lab,site=site,o=data.order,dest=data.receiving_site)
    if not origin:
        raise HTTPException(404,"Order or destination unavailable")
    if data.expires<=datetime.now(timezone.utc):
        raise HTTPException(422,"Future handoff deadline required")
    args=dict(lab=lab,site=data.receiving_site,who=data.worker,expires=data.expires)
    if data.purpose=="PROCESS":
        worker=await one(db,"""SELECT b.id FROM branch_sandbox.branch_memberships b JOIN laboratory_memberships m
            ON (m.user_id,m.laboratory_id)=(b.user_id,b.laboratory_id) JOIN users u ON u.id=b.user_id AND u.is_active
            WHERE m.is_active AND m.role='TECHNICIAN' AND b.approved_role=m.role AND b.user_id=:who AND b.laboratory_id=:lab
            AND b.branch_id=:site AND b.status='ACTIVE' AND b.revoked_at IS NULL AND b.starts_at<=now()
            AND (b.ends_at IS NULL OR b.ends_at>=:expires) LIMIT 1""",**args)
        term=None
    else:
        worker=await one(db,"""SELECT p.id FROM branch_sandbox.pathologist_assignments p JOIN laboratory_memberships m
            ON (m.user_id,m.laboratory_id)=(p.user_id,p.laboratory_id) JOIN users u ON u.id=p.user_id AND u.is_active
            WHERE m.is_active AND m.role='PATHOLOGIST' AND p.user_id=:who AND p.laboratory_id=:lab AND p.branch_id=:site
            AND p.revoked_at IS NULL AND p.starts_at<=now() AND p.credential_valid_until>=:expires
            AND (p.ends_at IS NULL OR p.ends_at>=:expires) ORDER BY p.starts_at DESC LIMIT 1""",**args)
        term=worker["id"] if worker else None
    if not worker:
        raise HTTPException(403,"Current named professional assignment required")
    item=await one(db,"""INSERT INTO branch_sandbox.branch_work_handoffs(id,laboratory_id,record_origin_id,sending_branch_id,
        receiving_branch_id,assigned_user_id,purpose,status,expires_at,professional_term_id)
        VALUES(gen_random_uuid(),:lab,:origin,:site,:dest,:who,:purpose,'PROPOSED',:expires,:term) RETURNING id,status""",
        lab=lab,origin=origin["id"],site=site,dest=data.receiving_site,who=data.worker,purpose=data.purpose,expires=data.expires,term=term)
    await record_audit_event(db,"CLINICAL_HANDOFF_PROPOSED",user.id,lab,details={"handoff":item["id"],"order":data.order,"branch":site})
    await db.commit()
    return item


@router.post("/{handoff}/accept")
async def accept(lab:UUID,site:UUID,handoff:UUID,user:Actor,db:DB):
    await govern(db,site,"WORK_DISPATCH",privileged=True)
    item=await one(db,"""UPDATE branch_sandbox.branch_work_handoffs SET status='ACCEPTED'
        WHERE laboratory_id=:lab AND receiving_branch_id=:site AND id=:id AND status='PROPOSED'
        AND expires_at>now() AND booking_sandbox.eligible(:lab,:site) RETURNING id,status""",lab=lab,site=site,id=handoff)
    if not item:
        raise HTTPException(409,"Pending handoff unavailable at this branch")
    await record_audit_event(db,"CLINICAL_HANDOFF_ACCEPTED",user.id,lab,details={"handoff":handoff,"branch":site})
    await db.commit()
    return item

