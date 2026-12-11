"""Collector-scoped field intake and custody transfer in the booking sandbox."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.services.audit import record_audit_event
from .app import Actor, BASE, DB, event, intake, locked_booking
from .contracts import CheckIn, Reason
from .scheduling import execute, one, rows

router = APIRouter(prefix="/lab-booking" + BASE + "/visits", tags=["Assigned home visits"])


@router.get("")
async def visits(lab: UUID, site: UUID, user: Actor, db: DB):
    await execute(db,"SELECT set_config('app.home_visit','collection',true)")
    return await rows(db, """SELECT v.booking,v.phase,b.reference,b.starts,b.ends,b.timezone
        FROM booking_sandbox.home_visit v LEFT JOIN booking_sandbox.bookings b
        ON (b.lab,b.site,b.id)=(v.lab,v.site,v.booking)
        WHERE v.lab=:lab AND v.site=:site AND v.worker=:worker AND booking_sandbox.collector_ok(v.lab,v.site,v.worker)
        AND (v.phase='COLLECTED' OR (v.phase='ASSIGNED' AND EXISTS(SELECT FROM booking_sandbox.collections c
        WHERE c.booking=v.booking AND c.collector=v.worker AND c.state='ASSIGNED'))) ORDER BY v.booking""",
        lab=lab,site=site,worker=user.id)


async def assigned(db,lab,site,booking,user,phase):
    task=await one(db,"""SELECT v.booking FROM booking_sandbox.home_visit v WHERE v.lab=:lab AND v.site=:site
        AND v.booking=:booking AND v.worker=:actor AND v.phase=:phase AND booking_sandbox.collector_ok(v.lab,v.site,v.worker)
        AND (v.phase!='ASSIGNED' OR EXISTS(SELECT FROM booking_sandbox.collections c WHERE c.booking=v.booking
        AND c.collector=v.worker AND c.state='ASSIGNED')) FOR UPDATE""",
        lab=lab,site=site,booking=booking,actor=user.id,phase=phase)
    if not task:
        raise HTTPException(404,"Active assigned visit unavailable")


@router.post("/{booking}/collect")
async def collect(lab:UUID,site:UUID,booking:UUID,data:CheckIn,user:Actor,db:DB):
    await assigned(db,lab,site,booking,user,"ASSIGNED")
    await execute(db,"SELECT set_config('app.home_visit','collection',true)")
    row=await locked_booking(db,lab,site,booking)
    now=datetime.now(timezone.utc)
    if row["method"]!="HOME" or row["status"]!="CONFIRMED" or not row["starts"]<=now<row["ends"]:
        raise HTTPException(409,"Confirmed home appointment in its visit window required")
    row=await intake(db,lab,site,booking,row,data,user)
    samples=await rows(db,"""UPDATE samples SET status='COLLECTED',collected_at=clock_timestamp(),collected_by_id=:worker
        WHERE tenant_id=:lab AND order_id=:order AND status='ORDERED' RETURNING barcode""",
        lab=lab,order=row["order_id"],worker=user.id)
    if not samples:
        raise HTTPException(409,"Ordered specimens required")
    await execute(db,"UPDATE test_orders SET status='COLLECTED' WHERE id=:order AND tenant_id=:lab",order=row["order_id"],lab=lab)
    await event(db,row,user,"SAMPLE_COLLECTED")
    await execute(db,"UPDATE booking_sandbox.collections SET state='COLLECTED' WHERE booking=:id",id=booking)
    await execute(db,"UPDATE booking_sandbox.home_visit SET phase='COLLECTED',order_id=:order WHERE booking=:id",
                  id=booking,order=row["order_id"])
    await db.commit()
    return {"phase":"COLLECTED","samples":samples}


@router.post("/{booking}/fail")
async def fail(lab:UUID,site:UUID,booking:UUID,data:Reason,user:Actor,db:DB):
    await assigned(db,lab,site,booking,user,"ASSIGNED")
    await execute(db,"SELECT set_config('app.home_visit','collection',true)")
    row=await locked_booking(db,lab,site,booking)
    if row["status"]!="CONFIRMED" or datetime.now(timezone.utc)<row["starts"]:
        raise HTTPException(409,"Visit has not started or appointment is closed")
    await event(db,row,user,"HOME_COLLECTION_FAILED",data.reason)
    await execute(db,"UPDATE booking_sandbox.collections SET state='SCHEDULED',collector=NULL WHERE booking=:id",id=booking)
    await execute(db,"UPDATE booking_sandbox.home_visit SET phase='FAILED' WHERE booking=:id",id=booking)
    await db.commit()
    return {"phase":"FAILED"}


@router.post("/{booking}/handoff")
async def handoff(lab:UUID,site:UUID,booking:UUID,user:Actor,db:DB):
    await assigned(db,lab,site,booking,user,"COLLECTED")
    await execute(db,"UPDATE booking_sandbox.home_visit SET phase='HANDED_OVER' WHERE booking=:id",id=booking)
    await record_audit_event(db,"HOME_SPECIMENS_HANDED_OVER",user.id,lab,details={"booking":booking,"branch":site})
    await db.commit()
    return {"phase":"HANDED_OVER"}

