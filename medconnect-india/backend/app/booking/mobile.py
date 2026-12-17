"""Authenticated in-app center. Registered only in the isolated booking factory."""
import hashlib
import hmac
import json
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import Field, StrictBool
from sqlalchemy.exc import IntegrityError

from app.api.doctor_access import assurance
from app.core.config import settings
from app.core.crypto import encrypt_aes_gcm
from app.core.database import set_tenant_context
from app.services.audit import record_audit_event
from .app import Actor, DB, govern, patient_id
from .contracts import Input
from .scheduling import execute, one, rows
from .staff import require_staff_factor

router = APIRouter(prefix="/lab-booking/mobile", tags=["TEST ONLY mobile"])
Workspace = Literal["PATIENT","DOCTOR","OWNER","BRANCH_ADMIN","RECEPTIONIST","TECHNICIAN","PHLEBOTOMIST","PATHOLOGIST"]
Category = Literal["appointments","booking","operations","consent","documents","reminders"]


async def scope(request:Request, user:Actor, db:DB, workspace:Workspace,
                lab:UUID|None=None, site:UUID|None=None):
    if workspace in ("PATIENT","DOCTOR"):
        if lab or site:
            raise HTTPException(422,"Individual inbox has no branch filter")
        if workspace=="PATIENT":
            patient_id(user)
        elif not (user.is_doctor and user.is_doctor_verified and
                  (await assurance(db,user,request.state.session_id))["verified"]):
            raise HTTPException(403,"Verified doctor session required")
    else:
        if lab is None or site is None:
            raise HTTPException(422,"Select an authorized branch")
        await set_tenant_context(db,lab)
        await require_staff_factor(request,db,user,lab)
        await govern(db,site,{"OWNER":"OWNER","BRANCH_ADMIN":"VOID","RECEPTIONIST":"PAY"}.get(workspace,"WORKLIST"))
        role = "LAB_ADMIN" if workspace in ("OWNER","BRANCH_ADMIN") else workspace
        if not await one(db,"""SELECT 1 FROM laboratory_memberships WHERE laboratory_id=:lab
                     AND user_id=:uid AND is_active AND role::text=:role""",lab=lab,uid=user.id,role=role):
            raise HTTPException(403,"This staff role is unavailable")
    await execute(db,"""SELECT set_config('app.mobile_workspace',:w,true),
        set_config('app.mobile_site',:branch,true)""",w=workspace,branch=str(site or ""))
    return user


# Both queries operate as medconnect_app_user. FORCE RLS is applied to each read.
PAGE_SQL = """WITH visible AS MATERIALIZED (
        SELECT id,kind,category,route,due,read_at IS NOT NULL AS read FROM mobile_notice.inbox
        WHERE owner=:uid AND (:cat='' OR category=:cat))
        SELECT count(*) FILTER(WHERE NOT read) AS unread,count(*) AS total,
        coalesce((SELECT jsonb_agg(to_jsonb(p) ORDER BY due DESC,id)
          FROM (SELECT * FROM visible ORDER BY due DESC,id LIMIT :lim OFFSET :off) p),'[]'::jsonb) AS items
        FROM visible"""
BADGE_SQL = """SELECT count(*) AS unread FROM mobile_notice.inbox
    WHERE owner=:uid AND read_at IS NULL AND (:cat='' OR category=:cat)"""


@router.get("/inbox")
async def inbox(db: DB, user=Depends(scope), category: Category | None = None,
                offset: int = Query(0, ge=0, le=100000), limit: int = Query(25, ge=1, le=50),
                count_only: bool = False):
    if count_only:
        return dict(await one(db, BADGE_SQL, uid=user.id, cat=category or ""))
    data = await one(db, PAGE_SQL, uid=user.id, cat=category or "", lim=limit, off=offset)
    return dict(data)


class Mark(Input):
    ids:list[UUID]=Field(min_length=1,max_length=50)
    read:StrictBool


@router.post("/inbox/read")
async def mark(body:Mark,db:DB,user=Depends(scope)):
    ids=set(body.ids)
    if len(ids)!=len(body.ids):
        raise HTTPException(422,"Duplicate notification")
    changed=await rows(db,"""UPDATE mobile_notice.inbox SET read_at=CASE WHEN :read THEN
        coalesce(read_at,clock_timestamp()) ELSE NULL END WHERE owner=:uid AND id=ANY(CAST(:ids AS uuid[]))
        RETURNING id""",uid=user.id,ids=list(ids),read=body.read)
    if len(changed)!=len(ids):
        await db.rollback()
        raise HTTPException(404,"Notification unavailable")
    await record_audit_event(db,"INBOX_MARKED",user.id,details={"count":len(ids),"read":body.read})
    await db.commit()
    return {"count":len(ids),"read":body.read}


@router.post("/inbox/{notice}/open")
async def open_notice(notice:UUID,db:DB,user=Depends(scope)):
    item=await one(db,"""UPDATE mobile_notice.inbox SET read_at=coalesce(read_at,clock_timestamp())
        WHERE owner=:uid AND id=:id RETURNING route,resource,workspace""",uid=user.id,id=notice)
    if not item:
        raise HTTPException(404,"Update unavailable. Refresh the inbox.")
    result={"route":item["route"]}
    if item["workspace"]=="PATIENT" and item["route"]=="reports":
        result["order"]=item["resource"]
    await record_audit_event(db,"INBOX_OPENED",user.id,details={"notice":str(notice)})
    await db.commit()
    return result


class Preferences(Input):
    push:StrictBool=False
    sms:StrictBool=False
    email:StrictBool=False
    reminders:StrictBool=True
    appointments:StrictBool=True
    booking:StrictBool=True
    operations:StrictBool=True
    language:Literal["en","hi"]="en"


@router.get("/preferences",response_model=Preferences)
async def preferences(user:Actor,db:DB):
    row=await one(db,"""SELECT push,sms,email,reminders,appointments,booking,operations,language
        FROM mobile_notice.preference WHERE owner=:u""",u=user.id)
    return Preferences(**dict(row)) if row else Preferences()


@router.put("/preferences",response_model=Preferences)
async def update_preferences(body:Preferences,user:Actor,db:DB):
    await execute(db,"""INSERT INTO mobile_notice.preference(owner,push,sms,email,reminders,appointments,booking,operations,language)
        VALUES(:uid,:push,:sms,:email,:reminders,:appointments,:booking,:operations,:language)
        ON CONFLICT(owner) DO UPDATE SET push=:push,sms=:sms,email=:email,booking=:booking,
        operations=:operations,appointments=:appointments,reminders=:reminders,language=:language,updated_at=now()""",
        uid=user.id,**body.model_dump())
    await record_audit_event(db,"NOTIFICATION_PREFERENCES_SAVED",user.id)
    await db.commit()
    return body


class Registration(Input):
    installation:UUID
    token:str=Field(min_length=32,max_length=4096,pattern="^[a-zA-Z0-9_.:-]+$",repr=False)


@router.put("/devices")
async def register(body:Registration,request:Request,user:Actor,db:DB):
    sid=request.state.session_id
    token=body.token.encode()
    key=hmac.digest(settings.SECRET_KEY.encode(),b"mobile-notice/device/v1","sha256")
    aad=f"{user.id}/{sid}/{body.installation}".encode()
    sealed=encrypt_aes_gcm(token,key,aad=aad)
    digest=hashlib.sha256(token).hexdigest()
    try:
        saved=await one(db,"""INSERT INTO mobile_notice.device(installation,owner,sid,digest,sealed)
          VALUES(:i,:u,:s,:d,CAST(:sealed AS jsonb))
          ON CONFLICT DO NOTHING RETURNING installation""",
          i=body.installation,u=user.id,s=sid,d=digest,sealed=json.dumps(sealed))
        if not saved:
            saved=await one(db,"""UPDATE mobile_notice.device SET digest=:d,sealed=CAST(:sealed AS jsonb),updated_at=clock_timestamp()
               WHERE installation=:i AND owner=:u AND sid=:s RETURNING installation""",i=body.installation,u=user.id,
               s=sid,d=digest,sealed=json.dumps(sealed))
            if not saved:
                raise HTTPException(409,"Registration unavailable")
        await record_audit_event(db,"NOTIFICATION_DEVICE_BOUND",user.id)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409,"Registration unavailable") from None
    return {"registered":True,"delivery":"BLOCKED"}


@router.delete("/devices/{installation}")
async def unregister(installation:UUID,user:Actor,db:DB):
    await execute(db,"DELETE FROM mobile_notice.device WHERE owner=:u AND installation=:i",u=user.id,i=installation)
    await record_audit_event(db,"NOTIFICATION_DEVICE_UNBOUND",user.id)
    await db.commit()
    return {"registered":False}


@router.get("/version")
async def version():
    return {"minimum":settings.MOBILE_MIN_BUILD,"latest":max(settings.MOBILE_MIN_BUILD,settings.MOBILE_LATEST_BUILD),
            "maintenance":settings.MOBILE_MAINTENANCE,"external_delivery":"BLOCKED"}
