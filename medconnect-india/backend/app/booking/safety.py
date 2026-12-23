"""TEST ONLY. Attributed source history and human-led exception handling."""
import json
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import text

from app.core.crypto import wrap_tenant_dek, unwrap_tenant_dek
from app.services.audit import record_audit_event
from .app import Actor, BASE, DB
from .contracts import Input
from .scheduling import execute, one, rows

router = APIRouter(prefix="/lab-booking"+BASE+"/safety", tags=["Assigned clinical safety"])


def seal(lab, payload):
    return json.dumps(wrap_tenant_dek(json.dumps(payload,default=str,allow_nan=False).encode(),lab))


async def observation(db,lab,site,user,row,data):
    rid=row["result_id"]
    current=await one(db,"""SELECT r.raw_machine_value AS prior,r.unit,r.sample_id,r.order_id,
            r.status,r.clinical_value,o.status AS order_state,s.barcode,s.status AS sample_state,
            b.serial AS previous_serial
        FROM test_results r JOIN samples s ON (s.tenant_id,s.order_id,s.id)=(r.tenant_id,r.order_id,r.sample_id)
        JOIN test_orders o ON (o.tenant_id,o.id)=(r.tenant_id,r.order_id)
        LEFT JOIN booking_sandbox.result_source b ON (b.lab,b.result)=(r.tenant_id,r.id)
        WHERE r.tenant_id=:l AND r.id=:r FOR UPDATE OF r,s,o""",l=lab,r=rid)
    if (not current or current["barcode"]!=data.barcode or current["order_id"]!=row["order_id"]
            or current["sample_state"]!="RECEIVED_LAB" or current["status"]!="RAW_MACHINE_UNVERIFIED"
            or current["order_state"] not in ("COLLECTED","PROCESSING")
            or await one(db,"SELECT id FROM diagnostic_reports WHERE tenant_id=:l AND order_id=:o LIMIT 1",
                         l=lab,o=row["order_id"])):
        raise HTTPException(409,"Current unreleased order and sample required")
    if (data.unit!=current["unit"] or data.raw_value!=data.raw_value.strip() or len(data.raw_value)>128
            or any(ord(c)<32 for c in data.raw_value)):
        raise HTTPException(422,"Exact source unit and bounded value required")
    if data.numeric_value is not None:
        try:
            value=Decimal(data.raw_value)
            if not value.is_finite() or value!=Decimal(str(data.numeric_value)):
                raise InvalidOperation
        except InvalidOperation:
            raise HTTPException(422,"Numeric representation differs from source") from None
    revision=1+await db.scalar(text("""SELECT coalesce(max(revision),0) FROM booking_sandbox.observation_history
        WHERE lab=:l AND result=:r"""),dict(l=lab,r=rid))
    if current["prior"] is not None:
        if not data.remark or len(data.remark.strip())<3 or current["prior"]==data.raw_value:
            raise HTTPException(409,"Distinct correction and documented reason required")
        if current["previous_serial"]!=data.analyzer_serial:
            raise HTTPException(409,"Source changes require separate review")
    gateway=db.info.get("gateway_result")==rid
    evidence=seal(lab,dict(result=rid,revision=revision,order=row["order_id"],sample=current["sample_id"],
        barcode=data.barcode,code=data.parameter_code,unit=data.unit,serial=data.analyzer_serial,
        previous=current["prior"],value=data.raw_value,reason=data.remark))
    await execute(db,"""INSERT INTO booking_sandbox.observation_history
        (lab,site,family,result,revision,actor,origin,evidence)
        VALUES(:l,:s,:o,:r,:v,:a,:src,CAST(:e AS jsonb))""",l=lab,s=site,o=row["order_id"],r=rid,
        v=revision,a=user.id,src="GATEWAY" if gateway else "MANUAL",e=evidence)
    await record_audit_event(db,"OBSERVATION_CORRECTED" if current["prior"] is not None else "OBSERVATION_RECORDED",
        user.id,lab,details={"result":rid,"revision":revision,"branch":site,"order":row["order_id"]})


async def require_clear(db,lab,order):
    # The release guard must see pending work even when processing and signing sites differ.
    if await db.scalar(text("SELECT booking_sandbox.pending_safety(:l,:o)"),dict(l=lab,o=order)):
        raise HTTPException(409,"Outstanding safety review requires an independent decision")


class Concern(Input):
    category: Literal["IDENTITY_MISMATCH","MISSING_INFORMATION","REJECTED_SAMPLE","CANCELLED_ORDER",
                      "DUPLICATE_RECORD","INCORRECT_BRANCH","REVIEW_REQUIRED","RECOLLECTION_REQUEST","ESCALATION"]
    reason: str = Field(min_length=3,max_length=240)


class Decision(Input):
    action: Literal["ACKNOWLEDGED","REVIEWED"]
    reason: str = Field(min_length=3,max_length=240)


async def append(db,user,lab,site,order,result,ticket,revision,category,stage,reason,policy):
    if len(reason.strip())<3:
        raise HTTPException(422,"Review reason required")
    await execute(db,"""INSERT INTO booking_sandbox.safety_review
        (ticket,revision,lab,site,family,result,category,actor,assigned,stage,evidence,policy)
        VALUES(:t,:v,:l,:s,:o,:r,:c,:a,:owner,:stage,CAST(:e AS jsonb),:p)""",
        t=ticket,v=revision,l=lab,s=site,o=order,r=result,c=category,a=user.id,
        owner=user.id if revision>1 else None,stage=stage,p=policy,
        e=seal(lab,dict(ticket=ticket,revision=revision,reason=reason)))
    await record_audit_event(db,"SAFETY_"+stage,user.id,lab,
        details={"branch":site,"order":order,"ticket":ticket,"revision":revision,"category":category,"policy":policy})
    await db.commit()
    return {"ticket":ticket,"stage":stage,"revision":revision}


@router.post("/{order}/{result}",status_code=201)
async def open_review(lab:UUID,site:UUID,order:UUID,result:UUID,data:Concern,user:Actor,db:DB):
    from .bench import tasks
    from .quality import current_policy
    task=next((x for x in await tasks(db,lab,site,user) if x["order_id"]==order and x["result_id"]==result),None)
    if not task:
        raise HTTPException(404,"Assigned result required")
    # Serialize against review, signature and release of this same observation.
    await one(db,"SELECT id FROM test_results WHERE tenant_id=:l AND id=:r FOR UPDATE",l=lab,r=result)
    if await one(db,"SELECT id FROM diagnostic_reports WHERE tenant_id=:l AND order_id=:o LIMIT 1",l=lab,o=order):
        raise HTTPException(409,"Use the issued report incident workflow")
    category=data.category
    policy=None
    if category=="ESCALATION":
        approved=await current_policy(db,lab,site,task["analyzer_serial"],task["parameter_code"])
        if not approved or not approved["spec"].get("escalation_category") or task["observed"] is None:
            raise HTTPException(409,"An active approved escalation policy and observation are required")
        category="ESCALATION_"+approved["spec"]["escalation_category"]
        policy=approved["id"]
    if await one(db,"""SELECT ticket FROM booking_sandbox.safety_review x
        WHERE lab=:l AND result=:r AND category=:c AND revision=1 AND NOT EXISTS
        (SELECT FROM booking_sandbox.safety_review y WHERE x.ticket=y.ticket AND y.revision=3) LIMIT 1""",
        l=lab,r=result,c=category):
        raise HTTPException(409,"Review already pending")
    return await append(db,user,lab,site,order,result,uuid4(),1,category,"OPEN",data.reason,policy)


@router.post("/{order}/reviews/{ticket}")
async def decide(lab:UUID,site:UUID,order:UUID,ticket:UUID,data:Decision,user:Actor,db:DB):
    from .release import case
    await case(db,lab,site,order)
    events=await rows(db,"""SELECT revision,stage,result,actor,category,policy FROM booking_sandbox.safety_review
        WHERE lab=:l AND site=:s AND family=:o AND ticket=:t ORDER BY revision""",l=lab,s=site,o=order,t=ticket)
    if not events:
        raise HTTPException(404,"Assigned review required")
    first=events[0]
    if first["actor"]==user.id or (len(events)>1 and events[1]["actor"]!=user.id):
        raise HTTPException(403,"Independent assigned reviewer required")
    if (len(events),data.action) not in ((1,"ACKNOWLEDGED"),(2,"REVIEWED")):
        raise HTTPException(409,"Current review stage required")
    return await append(db,user,lab,site,order,first["result"],ticket,len(events)+1,first["category"],
                        data.action,data.reason,first["policy"])


@router.get("/{order}")
async def history(lab:UUID,site:UUID,order:UUID,user:Actor,db:DB):
    role=await db.scalar(text("SELECT booking_sandbox.correction_role(:l,:s,:o)"),dict(l=lab,s=site,o=order))
    if not role:
        raise HTTPException(403,"Named clinical assignment required")
    out={}
    for table,query in (
        ("observation_history", """SELECT * FROM booking_sandbox.observation_history
            WHERE lab=:l AND site=:s AND family=:o ORDER BY at DESC LIMIT 100"""),
        ("safety_review", """SELECT * FROM booking_sandbox.safety_review
            WHERE lab=:l AND site=:s AND family=:o ORDER BY at DESC LIMIT 100"""),
    ):
        records=await rows(db,query,l=lab,s=site,o=order)
        out[table]=[]
        for row in records:
            evidence=json.loads(unwrap_tenant_dek(row["evidence"],lab))
            key="ticket" if table=="safety_review" else "result"
            if evidence[key]!=str(row[key]) or evidence["revision"]!=row["revision"]:
                raise HTTPException(409,"History verification failed")
            out[table].append({**row,"evidence":evidence})
    await record_audit_event(db,"SAFETY_HISTORY_ACCESSED",user.id,lab,details={"branch":site,"order":order})
    await db.commit()
    return out
