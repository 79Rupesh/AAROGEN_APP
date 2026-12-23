"""GATEWAY-002. Mounted only by the TEST ONLY booking application."""
import hashlib
import os
import time
from typing import Literal
from uuid import UUID, uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.exc import IntegrityError

from aarogen_gateway.delivery import Scope, content, signed
from aarogen_gateway.protocol import CODE, SERIAL, UNIT, ImportedObservation, parse
from app.core.config import settings
from app.core.database import set_tenant_context
from app.schemas.diagnostic import MachineResultIngest
from app.services.audit import record_audit_event
from .app import Actor, BASE, DB, govern
from . import bench, quality
from .scheduling import execute, one, rows

router = APIRouter(prefix="/lab-booking"+BASE+"/gateway", tags=["TEST ONLY gateway"])


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid",strict=True)


class Key(Input):
    public: str = Field(pattern=r"^[0-9a-f]{64}$")
    expires: int


class Enrollment(Key):
    profile: Literal["ASTM-TEST-1","HL7-TEST-1","ASTM-TEST-2","HL7-TEST-2"]
    serial: str = Field(pattern=f"^{SERIAL}$")
    display_name: str | None = Field(default=None,pattern=r"^TEST ONLY [A-Za-z0-9][A-Za-z0-9 ._-]{0,53}$")
    manufacturer: str | None = Field(default=None,pattern=r"^TEST ONLY [A-Za-z0-9][A-Za-z0-9 ._-]{0,53}$")
    model: str | None = Field(default=None,pattern=r"^TEST ONLY [A-Za-z0-9][A-Za-z0-9 ._-]{0,53}$")


class Mapping(Input):
    source: str = Field(pattern=r"^TEST ONLY [A-Za-z0-9 ._-]{1,80}$")
    external: str = Field(pattern=f"^{CODE}$")
    version: int = Field(ge=1,le=9999999)
    code: str = Field(pattern=f"^{CODE}$")
    unit: str | None = Field(pattern=f"^{UNIT}$")


class Reason(Input):
    reason: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9 ._-]{5,159}$")


class Envelope(Input):
    frame: str = Field(min_length=1,max_length=4096)
    pending: int = Field(ge=1,le=10000)
    failures: int = Field(ge=0,le=10000)


def key(name):
    if settings.ENVIRONMENT != "testing" or len(os.getenv(name,"")) != 64:
        raise HTTPException(503,"Isolated gateway keys required")
    return bytes.fromhex(os.environ[name])


def protect():
    return AESGCM(key("G2_TEST_SOURCE_KEY"))


async def scope(db,site):
    await execute(db,"SELECT set_config('app.gateway_site',:s,true)",s=str(site))


async def admin(db,lab,site,user):
    await govern(db,site,"OWNER",privileged=True)
    await quality.authority(db,lab,site,user,"DRAFT")
    await scope(db,site)


async def event(db,kind,lab,site,actor=None,**details):
    await record_audit_event(db,"G2_"+kind,actor,lab,details={"branch":site,**details})


async def device(db,machine):
    m=await one(db,"""SELECT * FROM gateway_test.machine WHERE id=:m AND binding_live
                  AND revoked IS NULL AND expires>clock_timestamp()
                  AND booking_sandbox.eligible(lab,site) FOR UPDATE""",m=machine)
    if not m:
        raise HTTPException(403,"Current device registration required")
    return m


async def check_key(db,data):
    public=bytes.fromhex(data.public)
    if not (time.time()<data.expires<=time.time()+86400) or len(set(public))<8:
        raise HTTPException(422,"TEST ONLY key or expiry invalid")
    if await one(db,"SELECT credential FROM gateway_test.key_history WHERE fingerprint=sha256(:v)",v=public):
        raise HTTPException(409,"New machine key required")
    return public


async def persist_credential(db, sql, **params):
    try:
        return await one(db, sql, **params)
    except IntegrityError as exc:
        await db.rollback()
        if getattr(exc.orig,"sqlstate",None)=="23505":
            raise HTTPException(409,"Registration unavailable") from None
        raise


@router.post("/register",status_code=201)
async def register(lab:UUID,site:UUID,user:Actor,db:DB,data:Enrollment):
    await admin(db,lab,site,user)
    public=await check_key(db,data)
    if not await one(db,"""SELECT serial FROM booking_sandbox.analyzer_binding
            WHERE lab=:l AND site=:s AND serial=:a AND revoked_at IS NULL""", l=lab,s=site,a=data.serial):
        raise HTTPException(403,"Approved branch binding required")
    machine,cred=uuid4(),uuid4()
    result=await persist_credential(db,"""INSERT INTO gateway_test.machine
        (lab,site,id,serial,profile,registered_by,credential,verify_key,expires,display_name,manufacturer,model)
        VALUES(:l,:s,:m,:a,:p,:u,:c,:v,to_timestamp(:t),:label,:maker,:model)
        ON CONFLICT DO NOTHING RETURNING id,credential""",
        label=data.display_name,maker=data.manufacturer,model=data.model,
        l=lab,s=site,m=machine,a=data.serial,p=data.profile,u=user.id,c=cred,v=public,t=data.expires)
    if not result:
        raise HTTPException(409,"Registration unavailable")
    await event(db,"REGISTERED",lab,site,user.id,machine=machine,credential=cred)
    await db.commit()
    return result


@router.post("/{machine}/rotate")
async def rotate(lab:UUID,site:UUID,machine:UUID,user:Actor,db:DB,data:Key):
    await admin(db,lab,site,user)
    await device(db,machine)
    public=await check_key(db,data)
    cred=uuid4()
    await persist_credential(db,"""UPDATE gateway_test.machine SET credential=:c,verify_key=:v,
                  expires=to_timestamp(:t) WHERE id=:m RETURNING id""",
                  m=machine,c=cred,v=public,t=data.expires)
    await event(db,"ROTATED",lab,site,user.id,machine=machine,credential=cred)
    await db.commit()
    return {"credential":cred}


@router.post("/{machine}/revoke")
async def revoke(lab:UUID,site:UUID,machine:UUID,user:Actor,db:DB,data:Reason):
    await admin(db,lab,site,user)
    if not await one(db,"""UPDATE gateway_test.machine SET revoked=clock_timestamp() WHERE id=:m
                     AND revoked IS NULL RETURNING id""",m=machine):
        raise HTTPException(404,"Registration unavailable")
    await event(db,"REVOKED",lab,site,user.id,machine=machine,reason=data.reason)
    await db.commit()
    return {"status":"REVOKED"}


@router.post("/{machine}/mappings",status_code=201)
async def draft(lab:UUID,site:UUID,machine:UUID,user:Actor,db:DB,data:Mapping):
    await admin(db,lab,site,user)
    await device(db,machine)
    catalog=await one(db,"""SELECT reference_ranges->>'unit' AS unit FROM test_catalog
                         WHERE tenant_id=:l AND code=:c AND is_active""",l=lab,c=data.code)
    if not catalog or catalog["unit"]!=data.unit:
        raise HTTPException(422,"Exact catalog code and unit required")
    result=await one(db,"""INSERT INTO gateway_test.mapping(lab,site,machine,external,version,code,unit,source,author)
        VALUES(:l,:s,:m,:external,:version,:code,:unit,:source,:u) ON CONFLICT DO NOTHING RETURNING version""",
        **data.model_dump(),l=lab,s=site,m=machine,u=user.id)
    if not result:
        raise HTTPException(409,"Immutable mapping version")
    await event(db,"MAPPING_DRAFT",lab,site,user.id,machine=machine,code=data.external,version=data.version)
    await db.commit()
    return result


@router.post("/{machine}/mappings/{external}/{version}/approve")
async def approve(lab:UUID,site:UUID,machine:UUID,external:str,version:int,user:Actor,db:DB):
    await quality.authority(db,lab,site,user,"APPROVE")
    await scope(db,site)
    await device(db,machine)
    result=await one(db,"""UPDATE gateway_test.mapping SET reviewer=:u,approved=clock_timestamp()
        WHERE machine=:m AND external=:x AND version=:v AND reviewer IS NULL AND author<>:u
        AND NOT EXISTS(SELECT FROM gateway_test.mapping WHERE machine=:m AND external=:x AND version>:v
                     AND approved IS NOT NULL) RETURNING version""",m=machine,x=external,v=version,u=user.id)
    if not result:
        raise HTTPException(409,"Independent new mapping approval required")
    await event(db,"MAPPING_APPROVED",lab,site,user.id,machine=machine,code=external,version=version)
    await db.commit()
    return result

async def match(db,m,frame):
    if m["serial"] != frame.serial or m["profile"] != frame.profile:
        return "ASSOCIATION",[]
    if frame.timestamp>int(time.time())+60:
        return "FUTURE_TIMESTAMP",[]
    if await one(db,"SELECT id FROM gateway_test.frame WHERE machine=:m AND external=:x LIMIT 1",
                 m=m["id"],x=frame.external):
        return "CONFLICT",[]
    slots=[]
    for reading in frame.readings:
        rule=await current_mapping(db,m["id"],reading.code)
        if not rule or rule["version"]!=frame.version:
            return "MAPPING",[]
        if reading.unit!=rule["unit"]:
            return "UNIT",[]
        candidates=await rows(db,"""SELECT r.id,r.unit,r.clinical_value,r.status,s.status AS sample,f.stamp,
            o.id AS order_id,o.status AS order_status,r.raw_machine_value
            FROM gateway_test.receipt a JOIN test_results r ON (r.tenant_id,r.id)=(a.lab,a.result)
            JOIN samples s ON (s.tenant_id,s.id,s.order_id)=(r.tenant_id,r.sample_id,r.order_id)
            JOIN test_orders o ON (o.tenant_id,o.id)=(s.tenant_id,s.order_id)
            LEFT JOIN gateway_test.slot x ON x.result=r.id LEFT JOIN gateway_test.frame f ON f.id=x.frame
            WHERE a.lab=:l AND a.site=:s AND s.barcode=:b AND r.parameter_code=:c LIMIT 2""",
            l=m["lab"],s=m["site"],b=frame.barcode,c=rule["code"])
        if len(candidates)!=1:
            return "SAMPLE_OR_ORDER",[]
        row=candidates[0]
        if frame.order and frame.order!=row["order_id"]:
            return "SAMPLE_OR_ORDER",[]
        if row["stamp"] is not None:
            return ("OUT_OF_ORDER" if row["stamp"]>frame.timestamp else "RESULT_CONFLICT"),[]
        if (row["order_status"] not in {"COLLECTED","PROCESSING"} or row["raw_machine_value"] is not None
            or row["sample"]!="RECEIVED_LAB" or row["status"]!="RAW_MACHINE_UNVERIFIED" or row["clinical_value"]!="PENDING"):
            return "STATE",[]
        if row["unit"]!=reading.unit or any(slot[0]==row["id"] for slot in slots):
            return "AMBIGUOUS",[]
        slots.append((row["id"],reading.code,rule["code"]))
    return None,slots


async def current_mapping(db,machine,external):
    # Select the latest approval first. An inactive/latest incompatible
    # catalog entry must never silently resurrect a superseded mapping.
    return await one(db,"""SELECT a.* FROM (
        SELECT * FROM gateway_test.mapping WHERE machine=:m AND external=:x AND approved IS NOT NULL
        ORDER BY version DESC LIMIT 1) a JOIN test_catalog c
        ON (c.tenant_id,c.code)=(a.lab,a.code)
        WHERE c.is_active AND c.reference_ranges->>'unit' IS NOT DISTINCT FROM a.unit""",
        m=machine,x=external)


async def authenticate(db,request,lab,site,machine):
    raw=bytearray()
    async for part in request.stream():
        if len(raw)+len(part)>8192:
            raise HTTPException(413,"Frame too large")
        raw.extend(part)
    if request.headers.get("content-type")!="application/json":
        raise HTTPException(415,"JSON required")
    await set_tenant_context(db,lab)
    await scope(db,site)
    try:
        cred=UUID(request.headers["x-g2-credential"])
        stamp=int(request.headers["x-g2-time"])
        proof=bytes.fromhex(request.headers["x-g2-proof"])
        if abs(int(time.time())-stamp)>60:
            raise ValueError
        m=await one(db,"""SELECT * FROM gateway_test.machine WHERE id=:m AND credential=:c
          AND revoked IS NULL AND binding_live AND expires>clock_timestamp()
          AND booking_sandbox.eligible(lab,site)""",m=machine,c=cred)
        if not m:
            raise ValueError
        route=Scope(lab,site,machine,cred).route
        Ed25519PublicKey.from_public_bytes(m["verify_key"]).verify(proof,signed(route,cred,stamp,raw))
    except (KeyError,ValueError,InvalidSignature):
        raise HTTPException(401,"Gateway authentication required") from None
    await execute(db,"SELECT pg_advisory_xact_lock(hashtextextended(:key,0))",key=str(lab))
    locked=await device(db,machine)
    if locked["credential"]!=cred:
        raise HTTPException(401,"Credential changed")
    await event(db,"AUTHENTICATED",lab,site,machine=machine)
    try:
        envelope=Envelope.model_validate_json(raw)
        if content(envelope.model_dump())!=raw or not envelope.frame.isascii() or envelope.failures>envelope.pending:
            raise ValueError
    except (ValidationError,ValueError):
        await event(db,"REJECTED",lab,site,machine=machine)
        await db.commit()
        raise HTTPException(422,"Invalid envelope") from None
    return locked,envelope


def aad(lab,site,machine,ident,digest):
    return f"G2:{lab}:{site}:{machine}:{ident}:{digest}".encode()


@router.post("/{machine}/frames")
async def ingest(lab:UUID,site:UUID,machine:UUID,request:Request,db:DB):
    m,envelope=await authenticate(db,request,lab,site,machine)
    source=envelope.frame.encode("ascii")
    digest=hashlib.sha256(source).hexdigest()
    await event(db,"RECEIVED",lab,site,machine=machine)
    existing=await one(db,"""UPDATE gateway_test.frame SET duplicates=duplicates+1 WHERE machine=:m AND digest=:d
              RETURNING id,external""",m=machine,d=digest)
    if existing:
        ident,external,outcome=existing["id"],existing["external"],"DUPLICATE"
    else:
        ident=uuid4()
        try:
            frame=parse(source)
        except ValueError:
            frame=None
        if frame:
            external=frame.external
            reason,slots=await match(db,m,frame)
        else:
            external,reason,slots=digest,"INVALID_FRAME",[]
        outcome="QUARANTINED" if reason else "STAGED"
        nonce=os.urandom(12)
        blob=nonce+protect().encrypt(nonce,source,aad(lab,site,machine,ident,digest))
        await execute(db,"""INSERT INTO gateway_test.frame
          (lab,site,id,machine,credential,external,digest,source,stamp,version,outcome,reason)
          VALUES(:l,:s,:i,:m,:c,:x,:d,:b,:t,:v,:o,:r)""",l=lab,s=site,i=ident,m=machine,c=m["credential"],
          x=external,d=digest,b=blob,t=frame.timestamp if frame else None,v=frame.version if frame else None,o=outcome,r=reason)
        for result,ext,code in slots:
            await execute(db,"""INSERT INTO gateway_test.slot(lab,site,frame,result,external,code)
                VALUES(:l,:s,:i,:r,:e,:c)""",l=lab,s=site,i=ident,r=result,e=ext,c=code)
        if reason:
            await event(db,"REJECTED",lab,site,frame=ident,reason=reason)
    await execute(db,"""UPDATE gateway_test.machine SET seen=clock_timestamp(),pending=:p,failures=:f WHERE id=:m""",
                  p=envelope.pending,f=envelope.failures,m=machine)
    await event(db,outcome,lab,site,machine=machine,frame=ident)
    receipt=dict(gateway=str(machine),external=external,digest=digest,outcome=outcome)
    receipt["proof"]=Ed25519PrivateKey.from_private_bytes(key("G2_TEST_ACK_KEY")).sign(b"G2-ACK"+content(receipt)).hex()
    await db.commit()
    return receipt

@router.get("")
async def monitor(lab:UUID,site:UUID,user:Actor,db:DB):
    from app.branch_sandbox.integration import allowed
    if not (await allowed(db,site,"OWNER") or await allowed(db,site,"VOID")):
        await govern(db,site,"WORKLIST")
        await quality.authority(db,lab,site,user,"OPERATE")
    await scope(db,site)
    machines=await rows(db,"""SELECT m.id,m.serial,m.profile,'SIMULATED' AS hardware,
        coalesce(m.display_name,m.serial) AS display_name,m.manufacturer,m.model,
        CASE WHEN NOT binding_live OR revoked IS NOT NULL OR expires<=now() THEN 'INACTIVE'
             WHEN m.seen IS NULL THEN 'NO_CONTACT' ELSE 'LAST_CONTACT_RECORDED' END AS connection,
        CASE WHEN count(*) FILTER(WHERE f.outcome='STAGED')>0 THEN 'TEST_ONLY_STAGED'
             ELSE 'UNVERIFIED' END AS compatibility,
        count(f.id) AS messages,max(f.received) FILTER(WHERE f.outcome='STAGED') AS last_accepted,
        (SELECT x.reason FROM gateway_test.frame x WHERE x.machine=m.id AND x.reason IS NOT NULL
          ORDER BY x.received DESC LIMIT 1) AS last_error,
        CASE WHEN NOT binding_live OR revoked IS NOT NULL THEN 'REVOKED' WHEN expires<=now() THEN 'EXPIRED'
             ELSE 'CONFIGURED' END AS status,m.seen,m.pending,m.failures,
        count(f.id) FILTER(WHERE outcome='STAGED') AS accepted,
        count(f.id) FILTER(WHERE outcome='QUARANTINED') AS quarantined,coalesce(sum(f.duplicates),0) AS duplicates
        FROM gateway_test.machine m LEFT JOIN gateway_test.frame f ON m.id=f.machine
        GROUP BY m.id ORDER BY m.registered DESC LIMIT 100""")
    mappings=await rows(db,"""SELECT m.serial,a.external,a.code,a.unit,a.version,a.source,a.approved,
        CASE WHEN a.approved IS NULL THEN 'DRAFT'
             WHEN a.version=max(a.version) FILTER(WHERE a.approved IS NOT NULL)
                  OVER(PARTITION BY a.machine,a.external) THEN 'APPROVED' ELSE 'SUPERSEDED' END AS status
        FROM gateway_test.mapping a JOIN gateway_test.machine m ON a.machine=m.id
        ORDER BY a.created DESC LIMIT 100""")
    holds=await rows(db,"""SELECT f.id,f.site,m.serial,f.external,f.received,f.version,f.reason,f.duplicates,
        CASE WHEN f.reason IN ('MAPPING','UNIT') THEN 'REJECTED' ELSE 'NOT_CONFIRMED' END AS mapping_status,
        CASE WHEN f.decided IS NULL THEN 'QUARANTINED' ELSE 'DISMISSED' END AS status
        FROM gateway_test.frame f JOIN gateway_test.machine m ON m.id=f.machine
        WHERE outcome='QUARANTINED' ORDER BY f.decided NULLS FIRST,f.received DESC LIMIT 100""")
    await event(db,"MONITOR",lab,site,user.id)
    await db.commit()
    return {"machines":machines,"mappings":mappings,"holds":holds}


@router.post("/quarantine/{ident}/dismiss")
async def dismiss(lab:UUID,site:UUID,ident:UUID,user:Actor,db:DB,data:Reason):
    await quality.authority(db,lab,site,user,"APPROVE")
    await scope(db,site)
    if not await one(db,"""UPDATE gateway_test.frame SET reviewer=:u,disposition=:r,decided=clock_timestamp()
        WHERE id=:i AND outcome='QUARANTINED' AND decided IS NULL RETURNING id""",u=user.id,r=data.reason,i=ident):
        raise HTTPException(409,"Open quarantine required")
    await event(db,"DISMISSED",lab,site,user.id,frame=ident)
    await db.commit()
    return {"status":"DISMISSED"}


async def staged(db,row):
    blob=row["source"]
    frame=parse(protect().decrypt(blob[:12],blob[12:],aad(row["lab"],row["site"],row["machine"],row["id"],row["digest"])))
    read=next(r for r in frame.readings if r.code==row["test"])
    if frame.digest!=row["digest"] or frame.external!=row["external"] or row["version"]!=frame.version:
        raise HTTPException(409,"Staging provenance unavailable")
    return frame,read


SLOTS="""SELECT f.*,x.result,x.code,x.external AS test,x.entered FROM gateway_test.slot x
        JOIN gateway_test.frame f ON f.id=x.frame WHERE f.outcome='STAGED'"""


@router.get("/worklist")
async def worklist(lab:UUID,site:UUID,user:Actor,db:DB):
    await quality.authority(db,lab,site,user,"OPERATE")
    await scope(db,site)
    tasks={r["result_id"]:r for r in await bench.tasks(db,lab,site,user)}
    incoming=[]
    if tasks:
        for row in await rows(db,SLOTS+" AND x.result=ANY(CAST(:ids AS uuid[]))",ids=list(tasks)):
            frame,read=await staged(db,row)
            task=tasks[row["result"]]
            # Recollection can reassign a pending result ID to a new sample.
            # Never show the previous sample's reading against its replacement.
            if (task["barcode"] != frame.barcode or (frame.order and frame.order != task["order_id"])
                    or task["parameter_code"] != row["code"]
                    or (not row["entered"] and task["sample_status"] != "RECEIVED_LAB")):
                continue
            source=ImportedObservation(row["machine"],frame.serial,lab,site,frame.barcode,task["order_id"],
                row["result"],read,row["code"],frame.external,frame.digest,frame.timestamp,
                int(row["received"].timestamp()),frame.version,task["result_status"])
            rule=await current_mapping(db,source.gateway,read.code)
            mapped=bool(rule and rule["version"]==source.mapping_version and rule["unit"]==read.unit
                        and rule["code"]==source.mapped_code)
            incoming.append(dict(id=source.result,barcode=source.sample,serial=source.device,external=source.message,
                order_id=source.order,source_time=source.source_time,profile=frame.profile,source_status=read.source_status,
                mapping_status="APPROVED" if mapped else "STALE",quarantine="NOT_HELD",
                code=source.mapped_code,version=source.mapping_version,source_code=read.code,observed=read.raw,unit=read.unit,
                received=row["received"],duplicates=row["duplicates"],qc=task["qc_outcome"],review=task["result_status"],
                status="ENTERED" if row["entered"] else "STAGED"))
    await event(db,"WORKLIST",lab,site,user.id)
    await db.commit()
    return incoming


@router.post("/worklist/{result}/enter")
async def enter(lab:UUID,site:UUID,result:UUID,user:Actor,db:DB):
    await quality.authority(db,lab,site,user,"OPERATE")
    await scope(db,site)
    row=await one(db,SLOTS+" AND x.result=:r AND x.entered IS NULL",r=result)
    if not row:
        raise HTTPException(409,"Pending staged result required")
    m=await device(db,row["machine"])
    frame,read=await staged(db,row)
    entries=await bench.assigned_sample(db,lab,site,user,frame.barcode)
    task=next((t for t in entries if t["result_id"]==result and t["parameter_code"]==row["code"]),None)
    rule=await current_mapping(db,m["id"],read.code)
    if (not task or task["observed"] is not None or not rule or rule["version"]!=frame.version
        or (frame.order and frame.order!=task["order_id"]) or frame.profile!=m["profile"]
        or rule["code"]!=row["code"] or rule["unit"]!=read.unit or read.unit!=task["unit"] or frame.serial!=m["serial"]):
        raise HTTPException(409,"Current association and empty result required")
    if not await one(db,"""UPDATE gateway_test.slot SET entered=clock_timestamp(),technician=:u
            WHERE result=:r AND entered IS NULL RETURNING result""",u=user.id,r=result):
        raise HTTPException(409,"Observation already entered")
    await event(db,"ENTERED",lab,site,user.id,frame=row["id"],result=result)
    data=MachineResultIngest(barcode=frame.barcode,parameter_code=row["code"],parameter_name=task["parameter_name"],
                  raw_value=read.raw,numeric_value=float(read.raw),unit=read.unit,analyzer_serial=frame.serial)
    # The ordinary bench writer owns commit and checks the live handoff, role, catalog and binding.
    db.info["gateway_result"]=result
    return await bench.result(lab,site,frame.barcode,data,user,db)
