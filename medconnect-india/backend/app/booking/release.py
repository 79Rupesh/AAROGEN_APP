"""Clinical release uses live D4 case authority and current quality evidence."""
import base64
from hashlib import sha256
from pydantic import Field
from app.core import crypto
from .contracts import Input
from uuid import UUID

from fastapi import APIRouter,HTTPException
from sqlalchemy import text


from app.api.v1 import diagnostics
from app.branch_sandbox.integration import allowed
from app.models.laboratory import LaboratoryRole
from app.schemas.diagnostic import ReportResponse,ReportSignRequest,ResultVerifyRequest
from app.services.audit import record_audit_event
from .app import Actor,BASE,DB,govern
from app.branch_sandbox.models import SandboxSigningKey
from .quality import evaluate
from .scheduling import rows,one

router=APIRouter(prefix="/lab-booking"+BASE,tags=["Assigned clinical verification"])


class KeyEnrollment(diagnostics.SigningKeyEnrollRequest):
    previous_key_id: UUID | None = None


@router.post("/signing-keys", status_code=201)
async def enroll(lab:UUID,site:UUID,data:KeyEnrollment,user:Actor,db:DB):
    await govern(db,site,"OWNER",privileged=True)
    if user.id == data.pathologist_user_id:
        raise HTTPException(403,"Independent enrollment authority required")
    active=await one(db,"""SELECT id,public_key_hex,status FROM pathologist_signing_keys
        WHERE laboratory_id=:lab AND user_id=:who ORDER BY key_version DESC LIMIT 1 FOR UPDATE""",lab=lab,who=data.pathologist_user_id)
    if (active and active["id"] != data.previous_key_id) or (not active and data.previous_key_id):
        raise HTTPException(409,"Confirm the latest registered key before rotation")
    if await one(db,"""SELECT id FROM pathologist_signing_keys WHERE laboratory_id=:lab AND user_id=:who
            AND public_key_hex=:key""",lab=lab,who=data.pathologist_user_id,key=data.public_key_hex.lower()):
        raise HTTPException(409,"Previously registered key")
    result=await diagnostics.persist_signing_key(lab,data,user,db)
    await db.execute(text("""UPDATE branch_sandbox.pathologist_signing_keys SET is_active=false,revoked_at=now()
        WHERE laboratory_id=:lab AND user_id=:who AND is_active"""),{"lab":lab,"who":data.pathologist_user_id})
    db.add(SandboxSigningKey(laboratory_id=lab,user_id=data.pathologist_user_id,public_key_hex=result["public_key_hex"]))
    await db.commit()
    return result


@router.get("/signing-key")
async def personal_key(lab:UUID,site:UUID,user:Actor,db:DB):
    key=await one(db,"""SELECT id,public_key_hex,key_version,status FROM pathologist_signing_keys
        WHERE laboratory_id=:lab AND user_id=:u ORDER BY key_version DESC LIMIT 1""",lab=lab,u=user.id)
    return key


@router.post("/signing-keys/{key}/revoke")
async def revoke_key(lab:UUID,site:UUID,key:UUID,user:Actor,db:DB):
    await govern(db,site,"OWNER",privileged=True)
    old=await one(db,"""UPDATE pathologist_signing_keys SET status='REVOKED',revoked_at=now()
        WHERE laboratory_id=:lab AND id=:key AND status='ACTIVE' RETURNING user_id,public_key_hex""",lab=lab,key=key)
    if not old:
        raise HTTPException(409,"Active signing key unavailable")
    await db.execute(text("""UPDATE branch_sandbox.pathologist_signing_keys SET is_active=false,revoked_at=now()
        WHERE laboratory_id=:lab AND user_id=:who AND public_key_hex=:pub AND is_active"""),
        {"lab":lab,"who":old["user_id"],"pub":old["public_key_hex"]})
    await record_audit_event(db,"PATHOLOGIST_SIGNING_KEY_REVOKED",user.id,lab,details={"key":key})
    await db.commit()
    return {"status":"REVOKED"}


@router.get("/assigned-cases")
async def assigned_cases(lab:UUID,site:UUID,user:Actor,db:DB):
    result=await rows(db,"""SELECT DISTINCT o.id,o.order_number,o.status FROM branch_sandbox.branch_work_handoffs h
        JOIN branch_sandbox.branch_record_origins g ON (g.laboratory_id,g.id)=(h.laboratory_id,h.record_origin_id)
        JOIN test_orders o ON (o.tenant_id,o.id)=(g.laboratory_id,g.record_id)
        WHERE h.laboratory_id=:lab AND h.receiving_branch_id=:site AND h.assigned_user_id=:u
        AND branch_sandbox.allowed(:site,'SIGN',o.id) AND booking_sandbox.eligible(:lab,:site)
        ORDER BY o.order_number LIMIT 100""",lab=lab,site=site,u=user.id)
    await record_audit_event(db,"ASSIGNED_CASES_VIEWED",user.id,lab,details={"branch":site})
    await db.commit()
    return result


async def case(db,lab,site,order):
    if not await allowed(db,site,"SIGN",order):
        raise HTTPException(403,"Current on-site signing assignment required")
    origin=await one(db,"""SELECT b.display_name FROM branch_sandbox.branch_record_origins g
        JOIN branch_sandbox.laboratory_branches b ON (b.laboratory_id,b.id)=(g.laboratory_id,g.origin_branch_id)
        WHERE g.laboratory_id=:lab AND g.record_id=:o AND g.record_type='ORDER' AND g.attribution_state='ASSIGNED'
        AND booking_sandbox.eligible(:lab,:site)""",lab=lab,site=site,o=order)
    if not origin:
        raise HTTPException(409,"Verified order origin required")
    results=await rows(db,"""SELECT r.id,r.status,r.parameter_code,r.clinical_value,r.unit,s.site AS processing_site
        FROM test_results r LEFT JOIN booking_sandbox.result_source s ON (s.lab,s.result)=(r.tenant_id,r.id)
        WHERE r.order_id=:order AND r.tenant_id=:lab ORDER BY r.id FOR UPDATE OF r""",order=order,lab=lab)
    if not results:
        raise HTTPException(409,"Clinical results required")
    return origin["display_name"],results


async def check_quality(db,lab,results,user,report=None,*,trace=None):
    from .safety import require_clear
    for row in results:
        order=await db.scalar(text("""SELECT o.id FROM test_orders o
            JOIN test_results r ON (r.tenant_id,r.order_id)=(o.tenant_id,o.id)
            JOIN samples s ON (s.tenant_id,s.id,s.order_id)=(r.tenant_id,r.sample_id,r.order_id)
            WHERE r.tenant_id=:l AND r.id=:r AND o.status<>'CANCELLED' AND s.status='RECEIVED_LAB'"""),
            dict(l=lab,r=row["id"]))
        if not order:
            raise HTTPException(409,"Current order and received sample required")
        await require_clear(db,lab,order)
        if not row["processing_site"]:
            raise HTTPException(409,"Branch-bound processing evidence required")
        reason=await evaluate(db,lab,row["processing_site"],row["id"],user,report,trace=trace)
        if reason:
            if report is None:
                await db.commit()
            raise HTTPException(409,reason)


@router.get("/cases/{order}")
async def inspect_case(lab:UUID,site:UUID,order:UUID,user:Actor,db:DB):
    _,results=await case(db,lab,site,order)
    await record_audit_event(db,"ASSIGNED_CASE_VIEWED",user.id,lab,details={"order":order})
    await db.commit()
    return results


@router.get("/cases/{order}/details")
async def case_details(lab: UUID, site: UUID, order: UUID, user: Actor, db: DB):
    branch, results = await case(db, lab, site, order)
    patient = await one(db, """SELECT p.full_name,p.permanent_patient_id,o.order_number,o.status
        FROM test_orders o JOIN lab_patient_records r ON (r.id,r.tenant_id)=(o.lab_patient_record_id,o.tenant_id)
        JOIN global_patients p ON p.id=r.global_patient_id WHERE o.tenant_id=:lab AND o.id=:order""",lab=lab,order=order)
    samples = await rows(db, """SELECT barcode,specimen_type,status,collected_at FROM samples
        WHERE tenant_id=:lab AND order_id=:order ORDER BY barcode""",lab=lab,order=order)
    decisions = await rows(db, """SELECT DISTINCT ON (d.result) d.result,d.outcome,d.at,d.evidence,
        p.spec->>'version' AS version,p.spec->>'sop' AS sop FROM booking_sandbox.quality_decision d
        LEFT JOIN booking_sandbox.quality_policy p ON (p.lab,p.id)=(d.lab,d.policy)
        WHERE d.lab=:lab AND d.result=ANY(:results) ORDER BY d.result,d.at DESC,d.id DESC""",
        lab=lab,results=[r["id"] for r in results])
    alerts = await rows(db, """SELECT id,created_at,details->>'parameter' AS parameter FROM audit_events
        WHERE laboratory_id=:lab AND event_type='CRITICAL_VALUE_ALERT'
        AND details->>'order'=:number ORDER BY created_at DESC""",lab=lab,number=patient["order_number"])
    reports = await rows(db, """SELECT id,version,status,signed_at,content_sha256 FROM diagnostic_reports
        WHERE tenant_id=:lab AND order_id=:order ORDER BY version DESC""",lab=lab,order=order)
    await record_audit_event(db,"ASSIGNED_CASE_DETAILS_VIEWED",user.id,lab,details={"order":order,"branch":site})
    await db.commit()
    return {"patient":patient,"branch":branch,"samples":samples,"results":results,"qc":decisions,"alerts":alerts,"reports":reports}


class ReturnForCorrection(Input):
    reason: str = Field(min_length=3,max_length=255)


@router.post("/cases/{order}/return")
async def return_for_correction(lab: UUID, site: UUID, order: UUID, data: ReturnForCorrection, user: Actor, db: DB):
    await case(db,lab,site,order)
    if await db.scalar(text("SELECT EXISTS(SELECT FROM diagnostic_reports WHERE tenant_id=:lab AND order_id=:order)"),
                       {"lab":lab,"order":order}):
        raise HTTPException(409,"Released reports require an approved amendment workflow")
    sent = await rows(db, """UPDATE test_results SET status='RAW_MACHINE_UNVERIFIED',technician_id=NULL,
        verified_at=NULL,verified_by_id=NULL,delta_flag=false,delta_change_percent=NULL
        WHERE tenant_id=:lab AND order_id=:order AND status IN ('TECH_REVIEWED','PATHOLOGIST_VERIFIED') RETURNING id""",
        lab=lab,order=order)
    if not sent:
        raise HTTPException(409,"No reviewed results to return")
    await record_audit_event(db,"RESULTS_RETURNED_FOR_CORRECTION",user.id,lab,
                             details={"order":order,"reason":data.reason,"results":[r["id"] for r in sent]})
    await db.commit()
    return {"returned":len(sent)}


@router.post("/cases/{order}/verify")
async def verify(lab:UUID,site:UUID,order:UUID,data:ResultVerifyRequest,user:Actor,db:DB):
    _,results=await case(db,lab,site,order)
    selected=[r for r in results if r["id"] in data.result_ids]
    if len(selected)!=len(data.result_ids):
        raise HTTPException(422,"Select distinct results from this case")
    await check_quality(db,lab,selected,user)
    return await diagnostics.pathologist_verify_results(
        lab,data,diagnostics.AssignedBookingContext(lab,LaboratoryRole.PATHOLOGIST),user,db
    )


async def pdf_for_release(db,lab,site,order,user):
    name,results=await case(db,lab,site,order)
    await check_quality(db,lab,results,user)
    version=await db.scalar(text("SELECT coalesce(max(version),0)+1 FROM diagnostic_reports WHERE order_id=:o"),{"o":order})
    pdf=await diagnostics.render_verified_pdf(lab,order,user,db,branch_name=name,version=version)
    return pdf,results


@router.get("/cases/{order}/verified-pdf")
async def pdf(lab:UUID,site:UUID,order:UUID,user:Actor,db:DB):
    await case(db,lab,site,order)
    if await db.scalar(text("SELECT EXISTS (SELECT FROM diagnostic_reports WHERE tenant_id=:l AND order_id=:o)"),
                       {"l":lab,"o":order}):
        raise HTTPException(409,"Use the protected issued report or amendment workflow")
    response,_=await pdf_for_release(db,lab,site,order,user)
    await record_audit_event(db,"VERIFIED_PDF_PREPARED",user.id,lab,details={"order":order,"branch":site})
    await db.commit()
    return response


@router.get("/cases/{order}/recipient")
async def recipient(lab:UUID,site:UUID,order:UUID,user:Actor,db:DB):
    await case(db,lab,site,order)
    return {"public_key":await diagnostics.get_order_recipient(db,order)}


class SignedRelease(Input):
    order_id: UUID
    report_pdf_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    signature_ed25519: str = Field(min_length=88,max_length=88)
    recipient_public_key: str = Field(min_length=43,max_length=44)
    supersedes: UUID | None = None
    amendment_reason: str | None = Field(None,min_length=3,max_length=480)


@router.post("/cases/{order}/release",response_model=ReportResponse,status_code=201)
async def release(lab:UUID,site:UUID,order:UUID,data:SignedRelease,user:Actor,db:DB):
    if order!=data.order_id:
        raise HTTPException(422,"Order mismatch")
    if data.supersedes or data.amendment_reason:
        raise HTTPException(409,"An approved correction workflow is required for amendments")
    response,results=await pdf_for_release(db,lab,site,order,user)
    if sha256(response.body).hexdigest()!=data.report_pdf_hash:
        raise HTTPException(409,"Digest differs from the current verified PDF")
    recipient=await diagnostics.get_order_recipient(db,order)
    if recipient!=data.recipient_public_key:
        raise HTTPException(409,"Patient encryption key changed")
    try:
        if len(base64.b64decode(data.signature_ed25519,validate=True))!=64:
            raise ValueError()
        public=base64.b64decode(recipient,validate=True)
        dek=crypto.generate_symmetric_dek()
        envelope=ReportSignRequest(**data.model_dump(),**crypto.encrypt_aes_gcm(response.body,dek),
                                   key_capsule=crypto.wrap_dek_for_recipient(dek,public))
    except ValueError:
        raise HTTPException(422,"Invalid signing or recipient key material") from None
    # Seal exactly the verified bytes. Client-supplied ciphertext could encrypt a different document.
    from .versioning import provenance
    report=await diagnostics.persist_signed_report(lab,envelope,user,db,
        provenance=(await provenance(db,lab,order))[0])
    # Evidence linkage, envelope, capsule and immutable clinical audit commit together.
    await check_quality(db,lab,results,user,report.id)
    if not await allowed(db,site,"SIGN",order):
        raise HTTPException(403,"Signing authority expired before commit")
    await db.commit()
    return report

