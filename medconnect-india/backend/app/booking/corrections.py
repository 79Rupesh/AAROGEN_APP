"""CLINICAL-005. TEST ONLY. Only registered by the isolated booking factory."""
import base64
import hashlib
import json
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.api.v1 import diagnostics
from app.core import crypto
from app.models.diagnostic import ResultFlag
from app.schemas.diagnostic import ReportSignRequest
from app.services.audit import record_audit_event
from .app import Actor, BASE, DB, govern
from .contracts import Input
from .release import case, check_quality
from .scheduling import execute, one, rows
from .staff import require_staff_factor
from .versioning import fingerprint, provenance, signing_message, visibility

router = APIRouter(prefix="/lab-booking"+BASE+"/corrections", tags=["TEST ONLY corrections"])
Reason = Annotated[str, Field(min_length=3, max_length=400, pattern=r"^[^\x00-\x1f\x7f]+$")]
Revision = Annotated[int, Field(strict=True, ge=1, le=10000)]
Digest = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
Category = Literal["CLINICAL","ADMINISTRATIVE","WITHDRAWAL","IDENTITY_INCIDENT"]


class OpenRequest(Input):
    action: Literal["REQUEST"]
    request_id: UUID
    source: UUID
    source_version: Revision
    digest: Digest
    category: Category
    reason: Reason
    support: str = Field("",max_length=600)


class Existing(Input):
    request_id: UUID
    revision: Revision


class Decision(Existing):
    action: Literal["CLARIFY","ANSWER","ACCEPT","REJECT","APPROVE","WITHDRAW"]
    reason: Reason


class Change(Input):
    result_id: UUID
    value: str = Field(min_length=1,max_length=64,pattern=r"^[^\x00-\x1f\x7f]+$")
    flag: ResultFlag


class Draft(Existing):
    action: Literal["SAVE"]
    notice: Reason
    changes: list[Change] = Field(max_length=100)


class Advance(Existing):
    action: Literal["SUBMIT","PREPARE"]


class Publish(Existing):
    action: Literal["RELEASE"]
    challenge: UUID
    digest: Digest
    signature: str = Field(min_length=88,max_length=88)


# The database stores each transition, including each draft revision, as a new row.
TRANSITIONS = {
    "CLARIFY": ({"REQUESTED","SUBMITTED"}, "CLARIFY"),
    "ANSWER": ({"CLARIFY"}, "REQUESTED"),
    "ACCEPT": ({"REQUESTED"}, "ACCEPTED"),
    "REJECT": ({"REQUESTED","ACCEPTED","SUBMITTED","APPROVED","PREPARED"}, "REJECTED"),
    "SAVE": ({"ACCEPTED","DRAFT"}, "DRAFT"),
    "SUBMIT": ({"DRAFT"}, "SUBMITTED"),
    "APPROVE": ({"SUBMITTED"}, "APPROVED"),
    "PREPARE": ({"APPROVED","PREPARED"}, "PREPARED"),
    "RELEASE": ({"PREPARED"}, "RELEASED"),
    "WITHDRAW": ({"ACCEPTED"}, "WITHDRAWN"),
}
AUTHOR = {"REQUEST","ANSWER","SAVE","SUBMIT"}
RECALL = {"WITHDRAWAL","IDENTITY_INCIDENT"}


def require(ok, message="Stale correction or invalid transition", code=409):
    if not ok:
        raise HTTPException(code,message)


async def authority(db,lab,site,order):
    return await db.scalar(text("SELECT booking_sandbox.correction_role(:l,:s,:o)"),
                           {"l":lab,"s":site,"o":order})


async def current(db,lab,site,order):
    role = await authority(db,lab,site,order)
    require(role,"Named assignment required",403)
    report = await one(db, """SELECT id,version,content_sha256 AS digest,
        encrypted_payload->>'provenance' AS provenance FROM diagnostic_reports
        WHERE tenant_id=:l AND order_id=:o AND signer_user_id IS NOT NULL AND status IN ('FINAL','AMENDED')
        ORDER BY version DESC LIMIT 1""",l=lab,o=order)
    require(report,"No issued report",404)
    return role,report


async def history(db,lab,site,order):
    return await rows(db, """SELECT * FROM booking_sandbox.correction_log
        WHERE lab=:l AND site=:s AND family=:o ORDER BY at DESC,revision DESC LIMIT 200""",
        l=lab,s=site,o=order)


async def details(db,lab,site,order):
    role, report = await current(db,lab,site,order)
    events = await history(db,lab,site,order)
    state = await visibility(db,lab,order,report["id"])
    before = []
    if state["lifecycle"] not in ("WITHDRAWN","ON_HOLD") and report["provenance"]:
        proof, values = await provenance(db,lab,order)
        require(proof==report["provenance"],"Source evidence changed. Escalate for incident review.")
        before = [{k:r[k] for k in ("id","parameter_code","parameter_name","clinical_value","unit",
                   "flag","applied_range","barcode","serial","technician_id")} for r in values]
    head = events[0] if events else None
    latest = head["data"] if head else {}
    return {"role":role,"family":order,"source":report["id"],"source_version":report["version"],
            "digest":report["digest"],"state":state["lifecycle"],"results":before,
            "request_id":head["request_id"] if head else None,"revision":head["revision"] if head else None,
            "draft":head["draft"] if head else None,"category":head["category"] if head else None,
            "stage":head["stage"] if head else "ISSUED","notice":latest.get("notice"),
            "changes":latest.get("changes",{}),"support":latest.get("support"),"qc":latest.get("qc",[]),
            "history":[{"stage":e["stage"],"at":e["at"],"revision":e["revision"],
                "reason":e["data"].get("decision"),"actor":e["actor"],"draft":e["draft"],
                "source":e["source"],"version":e["source_version"],"changes":e["data"].get("changes",{}),
                "notice":e["data"].get("notice")} for e in events]}


@router.get("")
async def queue(lab:UUID,site:UUID,user:Actor,db:DB,offset:int=Query(0,ge=0,le=100000)):
    await govern(db,site,"WORKLIST")
    items = await rows(db,"""SELECT d.order_id AS family,o.order_number,d.version,d.id AS source,
      c.stage,c.request_id,c.revision FROM diagnostic_reports d
      JOIN test_orders o ON (o.tenant_id,o.id)=(d.tenant_id,d.order_id)
      LEFT JOIN LATERAL (SELECT stage,request_id,revision FROM booking_sandbox.correction_log
        WHERE family=d.order_id AND lab=:l AND site=:s ORDER BY at DESC,revision DESC LIMIT 1) c ON true
      WHERE d.tenant_id=:l AND d.signer_user_id IS NOT NULL AND d.status IN ('FINAL','AMENDED')
      AND booking_sandbox.correction_role(:l,:s,d.order_id) IS NOT NULL
      AND NOT EXISTS(SELECT FROM diagnostic_reports r WHERE r.order_id=d.order_id AND r.version>d.version)
      ORDER BY d.signed_at DESC,d.id LIMIT 50 OFFSET :offset""",l=lab,s=site,offset=offset)
    await record_audit_event(db,"CORRECTION_QUEUE_VIEWED",user.id,lab,details={"site":site})
    await db.commit()
    return items


@router.get("/{order}")
async def inspect(lab:UUID,site:UUID,order:UUID,user:Actor,db:DB):
    try:
        result = await details(db,lab,site,order)
    except HTTPException as exc:
        await denied(db,user.id,lab,site,order,"VIEW",exc.status_code)
        raise
    await record_audit_event(db,"CORRECTION_COMPARED",user.id,lab,details={"site":site,"order":order})
    await db.commit()
    return result


async def denied(db,actor,lab,site,order,action,status):
    await db.rollback()
    await record_audit_event(db,"AMENDMENT_SIGNATURE_DENIED" if action=="RELEASE" else "CORRECTION_DENIED",
                             actor,lab,details={"site":site,"order":order,"action":action,"status":status,
                                                "correlation":str(uuid4())})
    await db.commit()


async def append(db, user, rec, data, kind=None):
    await execute(db,"""INSERT INTO booking_sandbox.correction_log
        (request_id,revision,lab,site,family,source,source_version,draft,category,stage,author,actor,data)
        VALUES (:request_id,:revision,:lab,:site,:family,:source,:source_version,:draft,:category,:stage,
        :author,:actor,CAST(:body AS jsonb))""",**rec,actor=user.id,body=json.dumps(data,allow_nan=False))
    await execute(db,"""INSERT INTO booking_sandbox.correction_inbox(request_id,revision,lab,site,family,stage)
        VALUES(:request_id,:revision,:lab,:site,:family,:stage)""",**rec)
    if kind:
        await execute(db,"""INSERT INTO booking_sandbox.version_notice
          (lab,site,family,source,previous_version,successor,kind,request_id,revision)
          VALUES(:lab,:site,:family,:source,:source_version,:successor,:kind,:request_id,:revision)""",
          **rec,successor=rec["draft"] if kind=="CORRECTED" else None,kind=kind)
    audit = {k:rec[k] for k in ("site","family","source","source_version","draft","request_id","revision")}
    await record_audit_event(db,"CORRECTION_"+rec["stage"],user.id,rec["lab"],details=audit)
    if kind=="CORRECTED":
        await record_audit_event(db,"REPORT_SUPERSEDED",user.id,rec["lab"],details=audit)
    if kind=="ON_HOLD":
        await record_audit_event(db,"REPORT_IDENTITY_HOLD",user.id,rec["lab"],details=audit)


async def clinical_step(db, request, user, rec, data, command):
    lab,site,order = rec["lab"],rec["site"],rec["family"]
    name,results = await case(db,lab,site,order)
    proof, values = await provenance(db,lab,order)
    require(proof==data["provenance"] and len(values)==len(results),"Original result evidence changed")
    trace = []
    await check_quality(db,lab,results,user,trace=trace)
    audit = {"request":rec["request_id"],"revision":rec["revision"],"branch":site}
    await record_audit_event(db,"AMENDMENT_QC_REVALIDATED",user.id,lab,details=audit)
    if command.action=="APPROVE":
        data.update(qc=trace,reviewer=str(user.id))
        return {}
    require(data["reviewer"]==str(user.id),"Assigned clinical reviewer required",403)
    require(data["qc"]==trace,"QC evidence changed. Return for further review.")
    key = await one(db,"""SELECT id,public_key_hex FROM pathologist_signing_keys
         WHERE laboratory_id=:l AND user_id=:u AND status='ACTIVE' AND revoked_at IS NULL FOR UPDATE""",
         l=lab,u=user.id)
    require(key,"No active professional signing key",403)
    recipient = await diagnostics.get_order_recipient(db,order)
    now = int(datetime.now(timezone.utc).timestamp())
    sid = str(request.state.session_id)
    if command.action=="PREPARE":
        data["proof"]={"challenge":str(uuid4()),"issued":now,"key":str(key["id"]),"session":sid}
    challenge = data["proof"]
    require(challenge["key"]==str(key["id"]) and challenge["session"]==sid and
            0<=now-challenge["issued"]<300,"Signing authorization expired",403)
    meta = {"id":str(rec["draft"]),"number":rec["source_version"]+1,"source":str(rec["source"]),
            "site":str(site),"challenge":challenge["challenge"],"issued":challenge["issued"],
            "key":challenge["key"],"context":fingerprint({k:data[k] for k in
             ("provenance","reason","changes","notice","reviewer","qc","original","prior_digest")})}
    report = await diagnostics.render_verified_pdf(lab,order,user,db,branch_name=name,version=meta["number"],
        amendment={**meta,"original":data["original"],"changes":data["changes"],"notice":data["notice"],
                   "issued":datetime.fromtimestamp(meta["issued"],timezone.utc).isoformat()})
    require(len(report.body)<=4*1024*1024,"PDF exceeds the permitted size",413)
    digest = hashlib.sha256(report.body).hexdigest()
    message = signing_message(lab,order,recipient,digest,meta)
    if command.action=="PREPARE":
        data["prepared_hash"]=fingerprint(message)
        return {"challenge":meta["challenge"],"digest":digest,"message":message,
                "pdf":base64.b64encode(report.body).decode()}
    require(str(command.challenge)==meta["challenge"] and digest==command.digest and
            fingerprint(message)==data["prepared_hash"],"Prepared version has changed")
    try:
        signature = base64.b64decode(command.signature,validate=True)
        valid = len(signature)==64 and crypto.verify_report_ed25519(message.encode(),
                    command.signature,bytes.fromhex(key["public_key_hex"]))
    except ValueError:
        valid=False
    require(valid,"Invalid amendment signature",400)
    dek = crypto.generate_symmetric_dek()
    envelope = ReportSignRequest(order_id=order, supersedes=rec["source"], amendment_reason=data["reason"],
        signature_ed25519=command.signature, report_pdf_hash=digest, recipient_public_key=recipient,
        **crypto.encrypt_aes_gcm(report.body,dek),
        key_capsule=crypto.wrap_dek_for_recipient(dek,base64.b64decode(recipient,validate=True)))
    issued = await diagnostics.persist_signed_report(lab,envelope,user,db,issuance=meta,provenance=proof)
    repeated = []
    await check_quality(db,lab,results,user,issued.id,trace=repeated)
    require(repeated==trace,"Changed QC evidence")
    return {"report_id":issued.id,"version":issued.version,"digest":digest}

async def transition(db, request, user, lab, site, order, command):
    role, report = await current(db,lab,site,order)
    action=command.action
    intended = "AUTHOR" if action in AUTHOR else "REVIEW"
    require(role==intended,"Insufficient correction authority",403)
    if role=="REVIEW":
        await govern(db,site,"WORKLIST",privileged=True)
    events=await history(db,lab,site,order)
    head=events[0] if events else None
    view=await visibility(db,lab,order,report["id"])
    require(view["lifecycle"]!="WITHDRAWN","Withdrawn reports cannot be reactivated")
    reply={}
    kind=None
    if action=="REQUEST":
        require(command.source==report["id"] and command.source_version==report["version"]
                and command.digest==report["digest"],"Select the latest issued version")
        require(view["lifecycle"]=="CURRENT","Report on hold")
        if head and head["request_id"]==command.request_id:
            require(head["author"]==user.id and head["data"]["input"]==fingerprint(command.model_dump(mode="json")))
            return {"request_id":head["request_id"],"revision":head["revision"],"stage":head["stage"]}
        require(not head or head["stage"] in ("REJECTED","RELEASED"),"Existing correction in progress")
        original = await db.scalar(text("SELECT id FROM diagnostic_reports WHERE tenant_id=:l AND order_id=:o AND version=1"),
                                   {"l":lab,"o":order})
        require(original,"Original report unavailable")
        prior=next((e for e in events if e["draft"]==report["id"] and e["stage"]=="RELEASED"),None)
        if command.category not in RECALL:
            require(report["provenance"] and (report["version"]==1 or prior),"Original evidence unavailable")
            require((await provenance(db,lab,order))[0]==report["provenance"],"Result provenance changed")
        rec=dict(request_id=command.request_id,revision=1,lab=lab,site=site,family=order,
                 source=report["id"],source_version=report["version"],draft=uuid4(),category=command.category,
                 stage="REQUESTED",author=user.id)
        data={"input":fingerprint(command.model_dump(mode="json")),"reason":command.reason,
              "decision":command.reason,"support":command.support,"original":str(original),
              "provenance":report["provenance"],"prior_digest":report["digest"],
              "previous":prior["data"]["changes"] if prior else {}}
        if command.category=="IDENTITY_INCIDENT":
            kind="ON_HOLD"
    else:
        require(head and head["source"]==report["id"] and head["request_id"]==command.request_id
                and head["revision"]==command.revision)
        require((head["author"]==user.id)==(role=="AUTHOR"),"Independent reviewer or original author required",403)
        rec={k:head[k] for k in ("request_id","lab","site","family","source","source_version","draft","category","author")}
        data=dict(head["data"])
        data["decision"]=getattr(command,"reason",None)
        permitted,next_stage=TRANSITIONS[action]
        require(head["stage"] in permitted)
        rec.update(revision=head["revision"]+1,stage=next_stage)
        if rec["category"] in RECALL:
            require(action in ("CLARIFY","ANSWER","ACCEPT","WITHDRAW","REJECT"))
            require(action!="REJECT" or rec["category"]!="IDENTITY_INCIDENT","Identity hold requires incident review")
        else:
            require(action!="WITHDRAW","A distinct withdrawal request is required")
        if action=="WITHDRAW":
            kind="WITHDRAWN"
        if action=="SAVE":
            proof,values=await provenance(db,lab,order)
            require(proof==data["provenance"],"Result provenance changed")
            ids={r["id"] for r in values}
            require(len(command.changes)==len({c.result_id for c in command.changes}) and
                    all(c.result_id in ids for c in command.changes),"Invalid result selection",422)
            require(rec["category"]=="CLINICAL" or not command.changes,"Administrative changes cannot alter results",422)
            changes=dict(data["previous"])
            for c in command.changes:
                changes[str(c.result_id)]={"value":c.value,"flag":c.flag.value}
            data.update(changes=changes,notice=command.notice)
        if action in ("APPROVE","PREPARE","RELEASE"):
            reply=await clinical_step(db,request,user,rec,data,command)
            if action=="RELEASE":
                kind="CORRECTED"
    await require_staff_factor(request,db,user,lab)
    require(await authority(db,lab,site,order)==intended,"Assignment expired",403)
    if role=="REVIEW":
        await govern(db,site,"WORKLIST",privileged=True)
    await append(db,user,rec,data,kind)
    await db.commit()
    return {"request_id":rec["request_id"],"revision":rec["revision"],"stage":rec["stage"],**reply}


@router.post("/{order}")
async def change(lab:UUID,site:UUID,order:UUID,request:Request,user:Actor,db:DB,
                 command:OpenRequest|Decision|Draft|Advance|Publish):
    uid=user.id
    try:
        return await transition(db,request,user,lab,site,order,command)
    except HTTPException as exc:
        await denied(db,uid,lab,site,order,command.action,exc.status_code)
        raise
    except IntegrityError:
        await denied(db,uid,lab,site,order,command.action,409)
        raise HTTPException(409,"Report or review state has changed") from None
