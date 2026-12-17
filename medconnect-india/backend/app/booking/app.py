"""Standalone LAB-002 service. All database connections are checked before use."""

import hashlib
import json
import math
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import TenantContext, get_current_user
from app.api.v1 import auth, billing, doctors, patients
from app.api.v1.clinical_entries import authorized_grant, DoctorOrder, prior_receipt
from app.api.doctor_access import require_doctor_session
from app.models.laboratory import LaboratoryRole
from app.schemas.patient import EncryptedReportResponse
from app.api.v1.diagnostics import place_order
from app.api.v1.patients import new_lab_record
from app.branch_sandbox.app import _verify_runtime
from app.branch_sandbox.integration import allowed, confirm_session
from app.branch_sandbox.models import SandboxRecordOrigin
from app.branch_sandbox.policy import require_fresh_step_up
from app.core.config import settings
from app.core.crypto import unwrap_tenant_dek, wrap_tenant_dek
from app.core.database import AsyncSessionLocal, get_db, set_tenant_context
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.schemas.diagnostic import OrderCreate
from app.schemas.patient import PatientCreate
from app.services.audit import record_audit_event

from .contracts import (
    Availability,
    CheckIn,
    Move,
    Offer,
    Quote,
    Reason,
    Reserve,
    Schedule,
)
from .scheduling import (
    available,
    catalog,
    change_load,
    execute,
    one,
    public_schedule,
    rows,
    selection,
)

router = APIRouter(prefix="/lab-booking", tags=["Laboratory appointments"])
DB = Annotated[AsyncSession, Depends(get_db)]
BASE = "/labs/{lab}/branches/{site}"


async def actor(
    request: Request, db: DB, user: Annotated[User, Depends(get_current_user)]
):
    lab = (request.path_params.get("lab") or request.path_params.get("lab_id")
           or request.path_params.get("laboratory_id"))
    sid = request.state.session_id
    if lab:
        try:
            lab = UUID(str(lab))
        except ValueError:
            raise HTTPException(422, "Invalid laboratory") from None
        if request.method != "GET":
            await execute(
                db,
                "SELECT pg_advisory_xact_lock(hashtextextended(:key,0))",
                key=str(lab),
            )
        await set_tenant_context(db, lab)
    await execute(
        db,
        "SELECT set_config('app.actor_id',:user,true),set_config('app.session_id',:sid,true)",
        user=str(user.id),
        sid=str(sid),
    )
    live = await one(
        db,
        """SELECT u.global_patient_id FROM user_sessions s JOIN users u ON u.id=s.user_id
        WHERE s.id=:sid AND u.id=:user AND u.is_active AND NOT s.is_revoked AND s.expires_at>clock_timestamp()
        FOR SHARE OF s,u""",
        user=user.id,
        sid=sid,
    )
    if not live:
        raise HTTPException(401, "Session expired")
    # Patient bookings and doctor orders have their own access checks. All
    # staff requests run through this dependency, including raw API calls.
    if lab and request.scope["route"].name not in {
        "reserve", "cancel", "reschedule", "doctor_order", "doctor_order_status",
    }:
        from .staff import require_staff_factor
        # A patient may still track their own booking through RLS.
        own = request.scope["route"].name == "workflow" and user.global_patient_id and await db.scalar(
            text("SELECT true FROM booking_sandbox.bookings WHERE lab=:lab AND id=:id AND patient=:patient"),
            dict(lab=lab, id=request.path_params["booking"], patient=user.global_patient_id),
        )
        if not own:
            await require_staff_factor(request, db, user, lab)
    if lab and request.method != "GET":
        await execute(
            db,
            "SELECT id FROM laboratory_memberships WHERE laboratory_id=:lab AND user_id=:user FOR SHARE",
            user=user.id,
            lab=lab,
        )
        await execute(
            db, "SELECT id FROM laboratories WHERE id=:lab FOR SHARE", lab=lab
        )
    return user


Actor = Annotated[User, Depends(actor)]


async def govern(db, site, operation, privileged=False):
    if not await allowed(db, site, operation):
        raise HTTPException(403, "Branch operation unavailable")
    if privileged:
        confirmed = await db.scalar(
            text("""SELECT confirmed_at FROM branch_sandbox.session_confirmations
            WHERE session_id=current_setting('app.session_id')::uuid
            AND laboratory_id=current_setting('app.current_tenant_id')::uuid""")
        )
        require_fresh_step_up(confirmed, datetime.now(timezone.utc))


def patient_id(user):
    if not user.global_patient_id:
        raise HTTPException(409, "Activate your existing digital health card first")
    return user.global_patient_id


def distance_km(lat, lon, profile):
    if lat is None or lon is None or profile.latitude is None:
        return None
    a, b = math.radians(lat), math.radians(profile.latitude)
    h = (
        math.sin((b - a) / 2) ** 2
        + math.cos(a)
        * math.cos(b)
        * math.sin(math.radians(profile.longitude - lon) / 2) ** 2
    )
    return round(12742 * math.asin(math.sqrt(min(1, h))), 1)


@router.get("/directory")
async def directory(
    db: DB,
    q: str = Query("", max_length=100),
    offset: int = Query(0, ge=0, le=10000),
    laboratory_id: UUID | None = None,
    limit: int = Query(25, ge=1, le=100),
    latitude: float | None = Query(None, ge=-90, le=90),
    longitude: float | None = Query(None, ge=-180, le=180),
):
    if (latitude is None) != (longitude is None):
        raise HTTPException(422, "Supply both coordinates")
    result = []
    skipped = 0
    # Keyset scanning keeps memory bounded when filtering by live, RLS-protected catalog names.
    last = UUID(int=0)
    while True:
        candidates = await rows(
            db,
            """SELECT s.*,l.name FROM booking_sandbox.sites s JOIN laboratories l ON l.id=s.lab
            WHERE site>:last AND (CAST(:lab AS uuid) IS NULL OR lab=:lab)
            AND booking_sandbox.eligible(lab,site) ORDER BY site LIMIT 50""",
            last=last,
            lab=laboratory_id,
        )
        if not candidates:
            break
        for r in candidates:
            last = r["site"]
            await set_tenant_context(db, r["lab"])
            branch = await db.scalar(
                text("""SELECT display_name FROM branch_sandbox.laboratory_branches
                WHERE id=:id AND site_verified AND status='ACTIVE'"""),
                {"id": last},
            )
            if not branch:
                continue
            profile = Schedule.model_validate(r["profile"])
            day = datetime.now(ZoneInfo(profile.timezone)).date()
            items = list((await catalog(db, r["lab"], last, day)).values())
            keywords = [
                r["name"],
                branch,
                profile.city,
                profile.district,
                profile.address,
                profile.pin,
            ]
            keywords.extend(f"{i['name']} {i['code']}" for i in items)
            if q.strip().casefold() not in " ".join(keywords).casefold():
                continue
            if skipped < offset:
                skipped += 1
                continue
            result.append(
                dict(
                    lab=r["lab"],
                    site=last,
                    laboratory=r["name"],
                    branch=branch,
                    verified=True,
                    profile=profile,
                    catalog=items,
                    distance_km=distance_km(latitude, longitude, profile),
                )
            )
            if len(result) == limit:
                return result
    return result


@router.get(BASE + "/schedule")
async def settings_for_owner(lab: UUID, site: UUID, user: Actor, db: DB):
    await govern(db, site, "OWNER")
    row = await one(
        db,
        "SELECT profile FROM booking_sandbox.sites WHERE lab=:lab AND site=:site",
        lab=lab,
        site=site,
    )
    return row["profile"] if row else None


@router.put(BASE + "/schedule")
async def configure(lab: UUID, site: UUID, data: Schedule, user: Actor, db: DB):
    await govern(db, site, "OWNER", True)
    current = await one(
        db,
        "SELECT profile FROM booking_sandbox.sites WHERE site=:site AND lab=:lab",
        site=site,
        lab=lab,
    )
    if current:
        previous = Schedule.model_validate(current["profile"])
        if any(
            getattr(previous, k) != getattr(data, k)
            for k in ("opens", "minutes", "timezone")
        ):
            future = await db.scalar(
                text("""SELECT EXISTS(SELECT FROM booking_sandbox.slot_load
                WHERE lab=:lab AND site=:site AND starts>=now() AND used>0)"""),
                {"lab": lab, "site": site},
            )
            if future:
                raise HTTPException(
                    409,
                    "Reschedule existing appointments before changing the time grid",
                )
    await execute(
        db,
        """INSERT INTO booking_sandbox.sites(lab,site,profile) VALUES(:lab,:site,CAST(:value AS jsonb))
        ON CONFLICT(lab,site) DO UPDATE SET profile=excluded.profile""",
        lab=lab,
        site=site,
        value=data.model_dump_json(),
    )
    await record_audit_event(
        db, "BOOKING_SCHEDULE_UPDATED", user.id, lab, details={"branch": site}
    )
    await db.commit()
    return data


@router.put(BASE + "/offers")
async def publish_offer(lab: UUID, site: UUID, data: Offer, user: Actor, db: DB):
    await govern(db, site, "OWNER", True)
    if not await one(
        db,
        """SELECT c.code FROM test_catalog c,booking_sandbox.sites s WHERE c.tenant_id=:lab
        AND c.code=:code AND s.lab=c.tenant_id AND s.site=:site""",
        lab=lab,
        site=site,
        code=data.code,
    ):
        raise HTTPException(404, "Configure the site and laboratory catalog first")
    await execute(
        db,
        """INSERT INTO booking_sandbox.offers(lab,site,code,effective,price,active,home,per_slot,turnaround_hours)
        VALUES(:lab,:site,:code,:effective,:price,:active,:home,:per_slot,:turnaround_hours)
        ON CONFLICT(lab,site,code,effective) DO UPDATE SET price=excluded.price,active=excluded.active,
        home=excluded.home,per_slot=excluded.per_slot,turnaround_hours=excluded.turnaround_hours""",
        lab=lab,
        site=site,
        **data.model_dump(),
    )
    await record_audit_event(
        db, "BOOKING_OFFER_UPDATED", user.id, lab, details={"branch": site}
    )
    await db.commit()
    return data


@router.get(BASE + "/catalog")
async def branch_catalog(lab: UUID, site: UUID, day: date, db: DB):
    await set_tenant_context(db, lab)
    await public_schedule(db, lab, site)
    return list((await catalog(db, lab, site, day)).values())


async def quote(db, lab, site, data, day, profile):
    items, resources, fee, total = selection(
        await catalog(db, lab, site, day), data.codes, data.method, data.pin, profile
    )
    slots = await available(db, lab, site, profile, day, resources)
    return Quote(
        timezone=profile.timezone, items=items, fee=fee, total=total, slots=slots
    ), resources


@router.post(BASE + "/availability", response_model=Quote)
async def availability(lab: UUID, site: UUID, data: Availability, db: DB):
    await set_tenant_context(db, lab)
    profile = await public_schedule(db, lab, site)
    result, _ = await quote(db, lab, site, data, data.day, profile)
    return result


def public_booking(row):
    keys = (
        "id",
        "reference",
        "lab",
        "site",
        "items",
        "starts",
        "ends",
        "timezone",
        "method",
        "fee",
        "total",
        "status",
        "order_id",
        "reason",
        "created_at",
        "updated_at",
    )
    return {k: row[k] for k in keys}


async def event(db, row, user, kind, reason=None):
    await execute(
        db,
        """INSERT INTO booking_sandbox.events(lab,site,booking,actor,kind,reason)
        VALUES(:lab,:site,:booking,:actor,:kind,:reason)""",
        lab=row["lab"],
        site=row["site"],
        booking=row["id"],
        actor=user.id,
        kind=kind,
        reason=reason,
    )
    await record_audit_event(
        db,
        kind,
        user.id,
        row["lab"],
        details={"booking": row["id"], "branch": row["site"]},
    )


async def locked_booking(db, lab, site, booking):
    row = await one(
        db,
        "SELECT * FROM booking_sandbox.bookings WHERE lab=:lab AND site=:site AND id=:id FOR UPDATE",
        lab=lab,
        site=site,
        id=booking,
    )
    if not row:
        raise HTTPException(404, "Booking unavailable")
    return row


@router.post(BASE + "/bookings")
async def reserve(lab: UUID, site: UUID, data: Reserve, user: Actor, db: DB):
    patient = patient_id(user)
    # This also serializes use of an idempotency key across different labs for the same patient.
    identity = await db.scalar(
        select(GlobalPatient).where(GlobalPatient.id == patient).with_for_update()
    )
    if (
        not identity
        or not identity.permanent_patient_id
        or identity.card_status != "ACTIVE"
    ):
        raise HTTPException(409, "Active digital patient identity required")
    payload = data.model_dump(mode="json", exclude={"request_id"})
    payload.update(
        starts=data.starts.astimezone(timezone.utc).isoformat(),
        expected_total=str(data.expected_total.quantize(Decimal(".01"))),
    )
    fingerprint = hashlib.sha256(
        json.dumps([str(lab), str(site), payload], sort_keys=True).encode()
    ).hexdigest()
    old = await one(
        db,
        "SELECT * FROM booking_sandbox.bookings WHERE patient=:p AND request_id=:k",
        p=patient,
        k=data.request_id,
    )
    if old:
        if old["fingerprint"] != fingerprint:
            raise HTTPException(409, "Booking request key was already used")
        return public_booking(old)
    profile = await public_schedule(db, lab, site)
    day = data.starts.astimezone(ZoneInfo(profile.timezone)).date()
    result, resources = await quote(db, lab, site, data, day, profile)
    slot = next((s for s in result.slots if s.starts == data.starts), None)
    if not slot or result.total != data.expected_total:
        raise HTTPException(
            409, "Availability or price changed. Review your appointment again"
        )
    await change_load(db, lab, site, slot.starts, resources, 1)
    row = await one(
        db,
        """INSERT INTO booking_sandbox.bookings(lab,site,patient,request_id,fingerprint,reference,
        starts,ends,timezone,method,items,fee,total,status) VALUES(:lab,:site,:p,:k,:hash,:ref,:start,:end,:tz,
        :method,CAST(:items AS jsonb),:fee,:total,'CONFIRMED') RETURNING *""",
        lab=lab,
        site=site,
        p=patient,
        k=data.request_id,
        hash=fingerprint,
        ref="BK-" + uuid4().hex.upper(),
        start=slot.starts,
        end=slot.ends,
        tz=profile.timezone,
        method=data.method,
        items=json.dumps(result.items),
        fee=result.fee,
        total=result.total,
    )
    if data.method == "HOME":
        cipher = wrap_tenant_dek(
            json.dumps([data.pin, data.address]).encode(), row["id"]
        )
        await execute(
            db,
            """INSERT INTO booking_sandbox.collections(lab,site,booking,address_cipher)
            VALUES(:lab,:site,:id,CAST(:cipher AS jsonb))""",
            lab=lab,
            site=site,
            id=row["id"],
            cipher=json.dumps(cipher),
        )
    await event(db, row, user, "BOOKING_CONFIRMED")
    await db.commit()
    return public_booking(row)


@router.get("/me")
async def my_bookings(user: Actor, db: DB, offset: int = Query(0, ge=0)):
    result = await rows(
        db,
        """SELECT * FROM booking_sandbox.bookings WHERE patient=:p
        ORDER BY starts DESC,id LIMIT 50 OFFSET :offset""",
        p=patient_id(user),
        offset=offset,
    )
    return [public_booking(r) for r in result]


@router.get(BASE + "/queue")
async def queue(
    lab: UUID,
    site: UUID,
    user: Actor,
    db: DB,
    day: date | None = None,
    reference: str = Query("", max_length=50),
    status: str = Query("", max_length=25),
    health_id: str = Query("", max_length=50),
    offset: int = Query(0, ge=0),
):
    await govern(db, site, "PAY")
    result = await rows(
        db,
        """SELECT b.* FROM booking_sandbox.bookings b JOIN global_patients p ON p.id=b.patient
        WHERE lab=:lab AND site=:site AND (CAST(:day AS date) IS NULL OR (starts AT TIME ZONE timezone)::date=:day)
        AND (:ref='' OR reference=:ref) AND (:state='' OR status=:state)
        AND (:hid='' OR p.permanent_patient_id=:hid OR p.legacy_patient_id=:hid)
        ORDER BY starts,id LIMIT 50 OFFSET :offset""",
        lab=lab,
        site=site,
        day=day,
        ref=reference,
        state=status,
        hid=health_id,
        offset=offset,
    )
    await record_audit_event(
        db, "BOOKING_QUEUE_VIEWED", user.id, lab, details={"branch": site}
    )
    await db.commit()
    return [public_booking(r) for r in result]


def booked_resources(row):
    return {
        code for item in row["items"] for code in [item["code"], *item["components"]]
    }


@router.post(BASE + "/bookings/{booking}/cancel")
async def cancel(
    lab: UUID, site: UUID, booking: UUID, data: Reason, user: Actor, db: DB
):
    row = await locked_booking(db, lab, site, booking)
    if row["status"] == "CANCELLED":
        return public_booking(row)
    if row["status"] != "CONFIRMED":
        raise HTTPException(409, "Only confirmed appointments may be cancelled")
    await change_load(db, lab, site, row["starts"], booked_resources(row), -1)
    await execute(
        db,
        """UPDATE booking_sandbox.collections SET state='CANCELLED',collector=NULL WHERE booking=:id""",
        id=booking,
    )
    row = await one(
        db,
        """UPDATE booking_sandbox.bookings SET status='CANCELLED',reason=:reason,updated_at=now()
        WHERE id=:id RETURNING *""",
        id=booking,
        reason=data.reason,
    )
    await event(db, row, user, "BOOKING_CANCELLED", data.reason)
    await db.commit()
    return public_booking(row)


@router.post(BASE + "/bookings/{booking}/no-show")
async def mark_no_show(lab: UUID, site: UUID, booking: UUID, user: Actor, db: DB):
    await govern(db, site, "PAY")
    row = await locked_booking(db, lab, site, booking)
    if row["status"] == "NO_SHOW":
        return public_booking(row)
    if row["status"] != "CONFIRMED" or row["ends"] > datetime.now(timezone.utc):
        raise HTTPException(409,"A confirmed appointment past its visit window is required")
    await execute(db,"""UPDATE booking_sandbox.collections SET state='CANCELLED',collector=NULL
        WHERE lab=:lab AND booking=:id""",lab=lab,id=booking)
    row = await one(db,"""UPDATE booking_sandbox.bookings SET status='NO_SHOW',updated_at=clock_timestamp()
        WHERE lab=:lab AND id=:id RETURNING *""",lab=lab,id=booking)
    await event(db, row, user, "BOOKING_NO_SHOW")
    await db.commit()
    return public_booking(row)


@router.post(BASE + "/bookings/{booking}/reschedule")
async def reschedule(
    lab: UUID, site: UUID, booking: UUID, data: Move, user: Actor, db: DB
):
    row = await locked_booking(db, lab, site, booking)
    if row["status"] != "CONFIRMED":
        raise HTTPException(409, "Only confirmed appointments may be moved")
    if row["starts"] == data.starts:
        return public_booking(row)
    profile = await public_schedule(db, lab, site)
    pin = None
    if row["method"] == "HOME":
        home = await one(
            db,
            "SELECT address_cipher FROM booking_sandbox.collections WHERE booking=:id",
            id=booking,
        )
        pin, _ = json.loads(unwrap_tenant_dek(home["address_cipher"], booking))
    day = data.starts.astimezone(ZoneInfo(profile.timezone)).date()
    items, resources, _, _ = selection(
        await catalog(db, lab, site, day),
        [i["code"] for i in row["items"]],
        row["method"],
        pin,
        profile,
    )
    if {i["code"]: i["components"] for i in items} != {
        i["code"]: i["components"] for i in row["items"]
    }:
        raise HTTPException(409, "Package changed. Review a new booking")
    slot = next(
        (
            s
            for s in await available(db, lab, site, profile, day, resources)
            if s.starts == data.starts
        ),
        None,
    )
    if not slot:
        raise HTTPException(409, "Requested time unavailable")
    await change_load(db, lab, site, row["starts"], resources, -1)
    await change_load(db, lab, site, slot.starts, resources, 1)
    await execute(
        db,
        "UPDATE booking_sandbox.collections SET state='SCHEDULED',collector=NULL WHERE booking=:id",
        id=booking,
    )
    row = await one(
        db,
        """UPDATE booking_sandbox.bookings SET starts=:start,ends=:end,updated_at=now()
        WHERE id=:id RETURNING *""",
        start=slot.starts,
        end=slot.ends,
        id=booking,
    )
    await event(db, row, user, "BOOKING_RESCHEDULED", data.reason)
    await db.commit()
    return public_booking(row)


@router.post(BASE + "/bookings/{booking}/check-in")
async def check_in(
    lab: UUID, site: UUID, booking: UUID, data: CheckIn, user: Actor, db: DB
):
    await govern(db, site, "PAY")
    row = await locked_booking(db, lab, site, booking)
    if row["method"] != "BRANCH":
        raise HTTPException(409, "Assigned field collector must check in this visit")
    result = await intake(db,lab,site,booking,row,data,user)
    await db.commit()
    return public_booking(result)


async def intake(db,lab,site,booking,row,data,user):
    patient = await db.scalar(
        select(GlobalPatient)
        .where(GlobalPatient.id == row["patient"])
        .with_for_update()
    )
    if (
        not patient
        or patient.card_status != "ACTIVE"
        or data.health_id
        not in (patient.permanent_patient_id, patient.legacy_patient_id)
    ):
        raise HTTPException(409, "Patient identity does not match this appointment")
    if row["status"] == "CHECKED_IN":
        return row
    if row["status"] != "CONFIRMED":
        raise HTTPException(409, "This booking cannot be checked in")
    records = (
        await db.scalars(
            select(LabPatientRecord)
            .where(
                LabPatientRecord.tenant_id == lab,
                LabPatientRecord.global_patient_id == patient.id,
                LabPatientRecord.is_active.is_(True),
            )
            .limit(2)
        )
    ).all()
    if len(records) > 1:
        raise HTTPException(409, "Resolve the ambiguous laboratory registration first")
    if not records and not patient.full_name:
        raise HTTPException(
            409, "Verify the patient name before creating the laboratory registration"
        )
    record = (
        records[0]
        if records
        else new_lab_record(
            lab, PatientCreate(full_name=patient.full_name or ""), patient
        )
    )
    if not records:
        db.add(record)
        await db.flush()
    order = await place_order(
        db,
        lab,
        OrderCreate(
            lab_patient_record_id=record.id,
            test_codes=[i["code"] for i in row["items"]],
        ),
        confirmed_items=row["items"],
        collection_fee=row["fee"],
        commit=False,
    )
    db.add(
        SandboxRecordOrigin(
            laboratory_id=lab,
            origin_branch_id=site,
            record_type="ORDER",
            record_id=order.id,
        )
    )
    row = await one(
        db,
        """UPDATE booking_sandbox.bookings SET order_id=:order,status='CHECKED_IN',updated_at=now()
        WHERE id=:id RETURNING *""",
        order=order.id,
        id=booking,
    )
    await event(db, row, user, "BOOKING_CHECKED_IN")
    return row


@router.put(BASE + "/bookings/{booking}/collector/{worker}")
async def assign(
    lab: UUID, site: UUID, booking: UUID, worker: UUID, user: Actor, db: DB
):
    await govern(db, site, "PAY")
    row = await locked_booking(db, lab, site, booking)
    if row["method"] != "HOME" or row["status"] != "CONFIRMED":
        raise HTTPException(409, "Home appointment unavailable")
    if not await db.scalar(
        text("SELECT booking_sandbox.collector_ok(:lab,:site,:worker)"),
        dict(lab=lab, site=site, worker=worker),
    ):
        raise HTTPException(403, "Qualified branch collector required")
    await execute(
        db,
        "UPDATE booking_sandbox.collections SET collector=:worker,state='ASSIGNED' WHERE booking=:id",
        worker=worker,
        id=booking,
    )
    await execute(db,"""INSERT INTO booking_sandbox.home_visit(booking,lab,site,worker,phase)
        VALUES(:id,:lab,:site,:worker,'ASSIGNED') ON CONFLICT(booking) DO UPDATE SET worker=excluded.worker,phase='ASSIGNED'""",
        id=booking,lab=lab,site=site,worker=worker)
    await event(db, row, user, "COLLECTOR_ASSIGNED")
    await db.commit()
    return {"state": "ASSIGNED"}


@router.get(BASE + "/bookings/{booking}/collection-address")
async def collection_address(lab: UUID, site: UUID, booking: UUID, user: Actor, db: DB):
    row = await one(
        db,
        """SELECT address_cipher FROM booking_sandbox.collections
        WHERE lab=:lab AND site=:site AND booking=:id AND state='ASSIGNED' AND collector=:worker
        AND booking_sandbox.collector_ok(lab,site,collector)""",
        lab=lab,
        site=site,
        id=booking,
        worker=user.id,
    )
    if not row:
        raise HTTPException(404, "Collection unavailable")
    pin, address = json.loads(unwrap_tenant_dek(row["address_cipher"], booking))
    await record_audit_event(
        db, "COLLECTION_ADDRESS_VIEWED", user.id, lab, details={"booking": booking}
    )
    await db.commit()
    return {"pin": pin, "address": address}


@router.get("/labs/{lab}/staff-sites")
async def staff_sites(lab: UUID, user: Actor, db: DB):
    return await rows(
        db,
        """SELECT id AS site,display_name AS branch,
        branch_sandbox.allowed(id,'OWNER',NULL) AS owner,
        branch_sandbox.allowed(id,'PAY',NULL) AS reception FROM branch_sandbox.laboratory_branches
        WHERE laboratory_id=:lab AND (branch_sandbox.allowed(id,'OWNER',NULL)
        OR branch_sandbox.allowed(id,'WORKLIST',NULL) OR branch_sandbox.allowed(id,'BRANCH_PROFILE',NULL))
        ORDER BY display_name,id""",
        lab=lab,
    )


@router.get(BASE + "/booking-statistics")
async def booking_statistics(lab: UUID,site: UUID,user: Actor,db: DB):
    if not (await allowed(db,site,"OWNER") or await allowed(db,site,"BRANCH_PROFILE")):
        raise HTTPException(403,"Branch statistics authority required")
    published=await one(db,"SELECT at,metrics FROM booking_sandbox.booking_publication WHERE lab=:lab AND site=:site",lab=lab,site=site)
    if not published:
        return {"status":"UNPUBLISHED"}
    return {"status":"PUBLISHED",**published}


@router.get(BASE + "/bookings/{booking}/workflow")
async def workflow(lab: UUID, site: UUID, booking: UUID, user: Actor, db: DB):
    row = await locked_booking(db, lab, site, booking)
    bill = await one(
        db, billing.invoice_query + " WHERE i.order_id=:order", order=row["order_id"]
    )
    samples = await rows(
        db,
        "SELECT barcode,status FROM samples WHERE order_id=:order ORDER BY barcode",
        order=row["order_id"],
    )
    reports = await rows(
        db,
        """SELECT id,version,status,signed_at FROM diagnostic_reports WHERE order_id=:order
        AND status IN ('FINAL','AMENDED') AND signer_user_id IS NOT NULL ORDER BY version""",
        order=row["order_id"],
    )
    return {
        "order_id": row["order_id"],
        "payment_status": (
            "UNBILLED"
            if not bill
            else "PAID"
            if bill["due"] == 0
            else "PARTIALLY_PAID"
            if bill["paid"]
            else "UNPAID"
        ),
        "invoice_id": bill["id"] if bill else None,
        "receipt_ids": [entry["id"] for entry in bill["receipts"]] if bill else [],
        "due": bill["due"] if bill else row["total"],
        "samples": samples,
        "reports": reports,
    }


@router.post(BASE + "/bookings/{booking}/invoice")
async def create_invoice(lab: UUID, site: UUID, booking: UUID, user: Actor, db: DB):
    await govern(db, site, "PAY")
    row = await locked_booking(db, lab, site, booking)
    if not row["order_id"]:
        raise HTTPException(409, "Check in the patient first")
    return await billing.issue_invoice(
        lab,
        billing.IssueInvoice(order_id=row["order_id"]),
        TenantContext(lab, LaboratoryRole.RECEPTIONIST),
        user,
        db,
    )


@router.post(BASE + "/bookings/{booking}/payment")
async def pay_booking(
    lab: UUID,
    site: UUID,
    booking: UUID,
    data: billing.ReceivePayment,
    user: Actor,
    db: DB,
):
    await govern(db, site, "PAY")
    row = await locked_booking(db, lab, site, booking)
    invoice = await db.scalar(
        text("SELECT id FROM lab_invoices WHERE order_id=:order"),
        {"order": row["order_id"]},
    )
    if not invoice:
        raise HTTPException(409, "Issue an invoice first")
    return await billing.record_payment(
        lab, invoice, data, TenantContext(lab, LaboratoryRole.RECEPTIONIST), user, db
    )


@router.post(BASE + "/bookings/{booking}/collect/{barcode}")
async def collect_at_desk(
    lab: UUID, site: UUID, booking: UUID, barcode: str, user: Actor, db: DB
):
    from app.api.v1.diagnostics import AssignedBookingContext, collect_sample

    await govern(db, site, "PAY")
    row = await locked_booking(db, lab, site, booking)
    if row["status"] != "CHECKED_IN" or row["method"] != "BRANCH":
        raise HTTPException(409, "Checked-in branch appointment required")
    sample = await one(
        db,
        "SELECT status FROM samples WHERE order_id=:order AND barcode=:code FOR UPDATE",
        order=row["order_id"],
        code=barcode,
    )
    if not sample:
        raise HTTPException(404, "Sample unavailable")
    if sample["status"] == "ORDERED":
        await event(db, row, user, "SAMPLE_COLLECTED")
        await collect_sample(
            lab, barcode, AssignedBookingContext(lab, LaboratoryRole.RECEPTIONIST), user, db
        )
    return {
        "barcode": barcode,
        "status": ("COLLECTED" if sample["status"] == "ORDERED" else sample["status"]),
    }


@router.get("/me/notifications")
async def notifications(user: Actor, db: DB, offset: int = Query(0, ge=0, le=100000)):
    from .versioning import report_notices
    page_end=offset+50
    feed=list(await rows(
        db,
        """SELECT e.id,e.kind,e.created_at,b.reference FROM booking_sandbox.events e
        JOIN booking_sandbox.bookings b ON b.id=e.booking WHERE b.patient=:p
        AND e.kind IN ('BOOKING_CONFIRMED','BOOKING_CANCELLED','BOOKING_RESCHEDULED','SAMPLE_COLLECTED')
        ORDER BY e.created_at DESC,e.id LIMIT :n""", p=patient_id(user), n=page_end))
    owned=await patients.list_patient_reports(user,db)
    updates=await report_notices(db,((r.tenant_id,r.report_id) for r in owned),page_end)
    for change in updates:
        instruction = ("View the updated report securely." if change["kind"]=="CORRECTED"
                       else "Do not use this report. Contact the laboratory.")
        feed.append({"id": change["id"], "kind": "REPORT_"+change["kind"],
                     "created_at": change["at"], "reference": instruction})
    feed.sort(key=lambda event:(-event["created_at"].timestamp(),str(event["id"])))
    return feed[offset:page_end]


@router.post(BASE + "/doctor-orders", status_code=201, dependencies=[Depends(require_doctor_session)])
async def doctor_order(lab: UUID, site: UUID, data: DoctorOrder, user: Actor, db: DB):
    grant = await authorized_grant(db, user, data.consent_id)
    if grant.disclosing_tenant_id != lab:
        raise HTTPException(403, "This consent does not cover the selected laboratory")
    previous, receipt = await prior_receipt(db, user, data, "DOCTOR_ORDER_CREATED", site)
    if previous:
        return {"id": previous["order"], "order_number": previous["reference"], "status": previous["initial_status"]}
    profile = await public_schedule(db, lab, site)
    if profile.closed:
        raise HTTPException(409, "Branch closed")
    items, _, _, _ = selection(
        await catalog(db, lab, site, datetime.now(ZoneInfo(profile.timezone)).date()),
        data.test_codes,
        "BRANCH",
        None,
        profile,
    )
    records = await rows(
        db,
        """SELECT id FROM lab_patient_records WHERE tenant_id=:lab AND global_patient_id=:pid
        AND is_active LIMIT 2""",
        lab=lab,
        pid=grant.global_patient_id,
    )
    if len(records) != 1:
        raise HTTPException(
            409, "The laboratory must identify one active patient record for this order"
        )
    order = await place_order(
        db,
        lab,
        OrderCreate(
            lab_patient_record_id=records[0]["id"],
            test_codes=data.test_codes,
            referring_doctor=user.full_name,
            clinical_notes=data.indication,
        ),
        confirmed_items=items,
        commit=False,
    )
    db.add(
        SandboxRecordOrigin(
            laboratory_id=lab,
            origin_branch_id=site,
            record_type="ORDER",
            record_id=order.id,
        )
    )
    await record_audit_event(
        db,
        "DOCTOR_ORDER_CREATED",
        user.id,
        lab,
        details={"consent_id": grant.id, "order": order.id, "branch": site,
                 "reference": order.order_number, "initial_status": order.status, **receipt},
    )
    await db.commit()
    return {"id": order.id, "order_number": order.order_number, "status": order.status}


@router.get(BASE + "/doctor-orders/{consent_id}", dependencies=[Depends(require_doctor_session)])
async def doctor_order_status(
    lab: UUID, site: UUID, consent_id: UUID, user: Actor, db: DB
):
    grant = await authorized_grant(db, user, consent_id)
    if grant.disclosing_tenant_id != lab:
        raise HTTPException(403, "Laboratory outside consent")
    return await rows(
        db,
        """SELECT o.id,o.order_number,o.status FROM test_orders o JOIN lab_patient_records p
        ON p.id=o.lab_patient_record_id JOIN branch_sandbox.branch_record_origins r ON r.record_id=o.id
        WHERE p.global_patient_id=:p AND r.origin_branch_id=:site AND r.laboratory_id=:lab AND r.record_type='ORDER'
        AND EXISTS(SELECT FROM audit_events a WHERE a.event_type='DOCTOR_ORDER_CREATED' AND a.user_id=:actor
        AND a.details->>'order'=o.id::text AND a.details->>'consent_id'=:consent)
        ORDER BY o.created_at DESC LIMIT 50""",
        p=grant.global_patient_id,
        site=site,
        lab=lab,
        actor=user.id,
        consent=str(consent_id),
    )


def create_app():
    from .staff import install_staff
    from .virtual_print import router as print_router
    from .gateway import router as gateway_router
    from .mobile import router as mobile_router
    from .corrections import router as correction_router
    from .bench import router as bench_router
    from .quality import router as quality_router
    from .release import router as release_router
    from .home import router as home_router
    from .handoffs import router as handoff_router
    from app.api.v1 import consent, clinical_entries
    if settings.ENVIRONMENT != "testing":
        raise RuntimeError("LAB-002 requires an isolated testing environment")
    app = FastAPI(title="AAROGEN laboratory booking sandbox", version="1.0")

    async def isolated_db():
        async with AsyncSessionLocal() as db:
            from sqlalchemy import event as sql_event
            from app.core.config import settings as runtime_settings

            @sql_event.listens_for(db.sync_session, "after_begin")
            def enable_inbox(_session, _transaction, connection):
                connection.execute(text("""SELECT set_config('app.android006','on',true),
                                   set_config('app.reminder_minutes',:lead,true)"""),
                                   {"lead":str(runtime_settings.MOBILE_REMINDER_MINUTES)})

            await _verify_runtime(db)
            db.info["clinical005"] = True
            yield db

    app.dependency_overrides[get_db] = isolated_db
    app.include_router(auth.router, prefix="/api/v1/auth")
    app.include_router(router, prefix="/api/v1")
    app.include_router(print_router, prefix="/api/v1")
    app.include_router(gateway_router, prefix="/api/v1")
    app.include_router(bench_router, prefix="/api/v1")
    app.include_router(mobile_router, prefix="/api/v1")
    app.include_router(correction_router, prefix="/api/v1")
    app.include_router(quality_router, prefix="/api/v1")
    app.include_router(release_router, prefix="/api/v1")
    app.include_router(home_router, prefix="/api/v1")
    app.include_router(handoff_router, prefix="/api/v1")
    app.include_router(clinical_entries.router, prefix="/api/v1")
    from app.api.v1 import clinical_004
    app.include_router(clinical_004.router, prefix="/api/v1")
    install_staff(app)
    from app.api.v1 import inventory
    app.get("/api/v1/laboratories/{laboratory_id}/reagents", dependencies=[Depends(actor)])(inventory.list_reagents)
    app.get("/api/v1/doctors/me")(doctors.get_doctor_overview)
    app.get("/api/v1/doctors/laboratories")(doctors.list_active_laboratories_for_doctor)
    app.get("/api/v1/doctors/consent-requests")(doctors.list_doctor_consent_requests)
    app.post("/api/v1/doctors/consent-requests", status_code=201)(doctors.request_patient_consent)
    app.get("/api/v1/doctors/notifications")(doctors.list_doctor_notifications)
    app.get("/api/v1/consent")(consent.list_my_consents)
    app.post("/api/v1/consent/{consent_id}/approve")(consent.approve_consent_grant)
    app.post("/api/v1/consent/{consent_id}/reject")(consent.reject_consent_grant)
    app.post("/api/v1/doctors/encryption-key/challenge")(doctors.create_doctor_key_challenge)
    app.post("/api/v1/doctors/encryption-key")(doctors.enroll_doctor_encryption_key)
    app.get("/api/v1/doctors/reports/{report_id}/capsule")(doctors.get_doctor_decryption_capsule)
    app.post("/api/v1/consent/{consent_id}/capsules")(consent.upload_doctor_key_capsules)
    app.post("/api/v1/consent/{consent_id}/revoke")(consent.revoke_consent_grant)
    app.put("/api/v1/patients/me/public-key")(patients.update_patient_public_key)
    app.get("/api/v1/patients/card")(patients.get_patient_digital_card)
    @app.get("/api/v1/patients/me/reports")
    async def patient_history(user: Actor, db: DB):
        history = await patients.list_patient_reports(user, db)
        items = []
        for report in history:
            await set_tenant_context(db, report.tenant_id)
            metadata = await one(db, """SELECT d.version,d.content_sha256,b.display_name AS branch_name,
                u.full_name AS pathologist_name FROM diagnostic_reports d JOIN test_orders o ON o.id=d.order_id
                LEFT JOIN branch_sandbox.branch_record_origins g ON (g.laboratory_id,g.record_id)=(d.tenant_id,o.id)
                    AND g.record_type='ORDER' AND g.attribution_state='ASSIGNED'
                LEFT JOIN branch_sandbox.laboratory_branches b ON (b.laboratory_id,b.id)=(g.laboratory_id,g.origin_branch_id)
                LEFT JOIN users u ON u.id=d.signer_user_id WHERE d.id=:report AND d.tenant_id=:lab""",
                report=report.report_id,lab=report.tenant_id)
            from .versioning import visibility
            view = await visibility(db,report.tenant_id,report.order_id,report.report_id)
            items.append({**report.model_dump(), **(metadata or {}), **view})
        return items

    @app.get(
        "/api/v1/patients/reports/{report_id}/encrypted",
        response_model=EncryptedReportResponse,
    )
    async def own_encrypted(report_id: UUID, user: Actor, db: DB):
        owned = await patients.list_patient_reports(user, db)
        if not any(
            item.report_id == report_id and item.has_patient_capsule for item in owned
        ):
            raise HTTPException(404, "Released report unavailable")
        report = next(r for r in owned if r.report_id==report_id)
        await set_tenant_context(db, report.tenant_id)
        from .versioning import protected_access
        state = await protected_access(db,report.tenant_id,report.order_id,report_id,user)
        bundle = await patients.get_encrypted_report(report_id, user, db)
        await db.commit()
        return bundle.model_copy(update={"issuance":state.get("issuance"),"lifecycle":state["lifecycle"],
                                         "tenant_id":report.tenant_id,"order_id":report.order_id})

    app.get("/api/v1/doctors/patients")(doctors.list_authorized_patients)
    app.get("/api/v1/doctors/reports")(doctors.list_authorized_reports)
    app.get("/api/v1/doctors/reports/{report_id}/encrypted")(
        doctors.get_doctor_authorized_report
    )
    app.post(
        "/api/v1/lab-booking/labs/{lab_id}/session/confirm",
        dependencies=[Depends(actor)],
    )(confirm_session)

    @app.exception_handler(RequestValidationError)
    async def invalid(_request, _error):
        return JSONResponse({"detail": "Invalid appointment request"}, status_code=422)

    @app.middleware("http")
    async def private_responses(request, call_next):
        if request.url.path.startswith("/api/v1/lab-booking"):
            peer = request.client.host if request.client else "unknown"
            bucket = "booking-" + hashlib.sha256(peer.encode()).hexdigest()[:48]
            async with AsyncSessionLocal() as limits:
                await _verify_runtime(limits)
                count = await limits.scalar(
                    text("""INSERT INTO ip_rate_limits AS r
                    (ip_address,request_count,window_start,updated_at) VALUES(:key,1,now(),now())
                    ON CONFLICT(ip_address) DO UPDATE SET
                    request_count=CASE WHEN r.window_start < now()-interval '1 minute' THEN 1 ELSE r.request_count+1 END,
                    window_start=CASE WHEN r.window_start < now()-interval '1 minute' THEN now() ELSE r.window_start END,
                    updated_at=now() RETURNING request_count"""),
                    {"key": bucket},
                )
                await limits.commit()
            if count > 180:
                return JSONResponse(
                    {"detail": "Please retry in a minute"},
                    status_code=429,
                    headers={"Retry-After": "60", "Cache-Control": "no-store"},
                )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
