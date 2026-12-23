"""Booking-origin bench work, limited to the technician's accepted processing tasks."""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from app.api.v1 import diagnostics
from app.models.laboratory import LaboratoryRole
from app.schemas.diagnostic import MachineResultIngest
from app.services.audit import record_audit_event
from .app import Actor, BASE, DB, govern
from .scheduling import rows

router = APIRouter(
    prefix="/lab-booking" + BASE + "/bench", tags=["Assigned technician tasks"]
)


async def tasks(db, lab, site, user, barcode=None):
    await govern(db, site, "WORKLIST")
    return await rows(
        db,
        """
        SELECT DISTINCT s.barcode,s.status AS sample_status,o.id AS order_id,
            r.id AS result_id,r.parameter_code,r.parameter_name,r.status AS result_status,r.unit,
            r.flag,r.applied_range,q.outcome AS qc_outcome,r.raw_machine_value AS observed,
            src.serial AS analyzer_serial
        FROM branch_sandbox.branch_work_handoffs h
        JOIN branch_sandbox.branch_record_origins g ON (g.laboratory_id,g.id)=(h.laboratory_id,h.record_origin_id)
        JOIN laboratory_memberships m ON (m.laboratory_id,m.user_id)=(h.laboratory_id,h.assigned_user_id)
        JOIN test_orders o ON (o.tenant_id,o.id)=(g.laboratory_id,g.record_id)
        JOIN samples s ON (s.tenant_id,s.order_id)=(o.tenant_id,o.id)
        JOIN test_results r ON (r.tenant_id,r.order_id,r.sample_id)=(s.tenant_id,s.order_id,s.id)
        LEFT JOIN booking_sandbox.result_source src ON src.lab=:lab AND src.site=:site AND src.result=r.id
        LEFT JOIN LATERAL (SELECT outcome FROM booking_sandbox.quality_decision WHERE lab=:lab AND site=:site
             AND result=r.id ORDER BY at DESC,id DESC LIMIT 1) q ON true
        WHERE h.laboratory_id=:lab AND h.receiving_branch_id=:site AND h.assigned_user_id=:actor
          AND m.is_active AND m.role='TECHNICIAN' AND g.record_type='ORDER' AND g.attribution_state='ASSIGNED'
          AND h.status='ACCEPTED' AND h.purpose='PROCESS' AND h.expires_at>clock_timestamp()
          AND booking_sandbox.eligible(:lab,:site) AND (CAST(:barcode AS text) IS NULL OR s.barcode=:barcode)
        ORDER BY s.barcode,r.id LIMIT 100""",
        lab=lab,
        site=site,
        actor=user.id,
        barcode=barcode,
    )


@router.get("")
async def worklist(lab: UUID, site: UUID, user: Actor, db: DB):
    result = await tasks(db, lab, site, user)
    await record_audit_event(
        db, "BOOKING_BENCH_VIEWED", user.id, lab, details={"branch": site}
    )
    await db.commit()
    return result


async def assigned_sample(db, lab, site, user, barcode):
    entries = await tasks(db, lab, site, user, barcode)
    if not entries:
        raise HTTPException(404, "Assigned sample unavailable")
    return entries


@router.post("/{barcode}/receive")
async def receive(lab: UUID, site: UUID, barcode: str, user: Actor, db: DB):
    entries=await assigned_sample(db, lab, site, user, barcode)
    custody=await db.scalar(text("SELECT phase FROM booking_sandbox.home_visit WHERE lab=:lab AND order_id=:order"),
                            {"lab":lab,"order":entries[0]["order_id"]})
    if custody and custody!="HANDED_OVER":
        raise HTTPException(409,"Collector handoff required before laboratory receipt")
    # Record only the branch that actually received this sample. The existing
    # diagnostics transaction commits these IDs or rolls them back with receipt.
    from .gateway import scope
    await scope(db,site)
    for row in entries:
        await db.execute(text("""INSERT INTO gateway_test.receipt(lab,site,result,actor)
            VALUES(:l,:s,:r,:u) ON CONFLICT DO NOTHING"""),dict(l=lab,s=site,r=row["result_id"],u=user.id))
    await record_audit_event(
        db, "BOOKING_SAMPLE_RECEIVED", user.id, lab, details={"branch": site}
    )
    sample = await diagnostics.receive_sample(
        lab, barcode, diagnostics.AssignedBookingContext(lab, LaboratoryRole.TECHNICIAN), db
    )
    return {"barcode": sample.barcode, "status": sample.status}


@router.post("/{barcode}/reject")
async def reject(
    lab: UUID,
    site: UUID,
    barcode: str,
    data: diagnostics.RejectSample,
    user: Actor,
    db: DB,
):
    await assigned_sample(db, lab, site, user, barcode)
    if len(data.reason.strip()) < 3:
        raise HTTPException(422, "Record a rejection reason")
    return await diagnostics.reject_sample(
        lab, barcode, data, diagnostics.AssignedBookingContext(lab, LaboratoryRole.TECHNICIAN), user, db
    )


@router.post("/{barcode}/result")
async def result(
    lab: UUID, site: UUID, barcode: str, data: MachineResultIngest, user: Actor, db: DB
):
    entries = await assigned_sample(db, lab, site, user, barcode)
    row = next((r for r in entries if r["parameter_code"] == data.parameter_code), None)
    if (
        row is None
        or barcode != data.barcode
        or row["parameter_name"] != data.parameter_name
    ):
        raise HTTPException(422, "Result must match an ordered parameter and sample")
    if (
        row["sample_status"] != "RECEIVED_LAB"
        or row["result_status"] != "RAW_MACHINE_UNVERIFIED"
    ):
        raise HTTPException(409, "Sample or result is outside the entry stage")
    from .gateway import scope
    await scope(db,site)
    if db.info.get("gateway_result") != row["result_id"] and await db.scalar(
        text("SELECT true FROM gateway_test.slot WHERE result=:r"),{"r":row["result_id"]}):
        raise HTTPException(409,"Use assigned staging review for gateway results")
    if not data.raw_value.strip() or (row["unit"] and data.unit != row["unit"]):
        raise HTTPException(422, "Enter an observed value in the configured unit")
    if not await db.scalar(
        text("SELECT is_active FROM test_catalog WHERE tenant_id=:lab AND code=:code"),
        {"lab": lab, "code": data.parameter_code},
    ):
        raise HTTPException(409, "Test unavailable")
    from .safety import observation
    await observation(db,lab,site,user,row,data)
    await record_audit_event(
        db, "BOOKING_RESULT_ENTERED", user.id, lab, details={"result": row["result_id"]}
    )
    if data.analyzer_serial:
        binding=await db.scalar(text("SELECT serial FROM booking_sandbox.analyzer_binding WHERE lab=:lab AND site=:site AND serial=:serial AND revoked_at IS NULL"),
                                dict(lab=lab,site=site,serial=data.analyzer_serial))
        if not binding:
            raise HTTPException(409,"Analyzer is not bound to this branch")
        await db.execute(text("""INSERT INTO booking_sandbox.result_source VALUES(:result,:lab,:site,:serial)
            ON CONFLICT(result) DO UPDATE SET serial=excluded.serial,site=excluded.site"""),
            dict(result=row["result_id"],lab=lab,site=site,serial=binding))
    elif await db.scalar(text("SELECT serial FROM booking_sandbox.result_source WHERE result=:result"),{"result":row["result_id"]}):
        raise HTTPException(422,"Specify the bound analyzer when updating this result")
    saved = await diagnostics.ingest_machine_result(
        lab, data, diagnostics.AssignedBookingContext(lab, LaboratoryRole.TECHNICIAN), db, user
    )
    return {"id": saved.id, "status": saved.status}


@router.post("/{barcode}/review")
async def review(lab:UUID,site:UUID,barcode:str,data:diagnostics.ResultReviewRequest,user:Actor,db:DB):
    from .quality import evaluate
    entries=await assigned_sample(db,lab,site,user,barcode)
    if not set(data.result_ids).issubset({r["result_id"] for r in entries}):
        raise HTTPException(404,"Result outside assigned sample")
    from .safety import require_clear
    await require_clear(db,lab,entries[0]["order_id"])
    for result_id in data.result_ids:
        reason=await evaluate(db,lab,site,result_id,user)
        if reason:
            await db.commit()
            raise HTTPException(409,reason)
    return await diagnostics.technician_review_results(lab,data,diagnostics.AssignedBookingContext(lab,LaboratoryRole.TECHNICIAN),user,db)
