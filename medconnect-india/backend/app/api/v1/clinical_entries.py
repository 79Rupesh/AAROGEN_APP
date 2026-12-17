import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.doctor_access import require_doctor_session
from app.models.audit import AuditEvent
from app.api.v1.diagnostics import place_order
from app.core.crypto import wrap_tenant_dek, unwrap_tenant_dek
from app.core.database import get_db, set_tenant_context
from app.models.clinical_entry import ClinicalEntry
from app.models.consent import ConsentGrant, ConsentStatus, ConsentScope
from app.models.diagnostic import TestCatalog
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.schemas.diagnostic import OrderCreate
from app.services.audit import record_audit_event

router = APIRouter()
RequiredText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class Consultation(BaseModel):
    kind: Literal["Consultation"]
    complaint: RequiredText
    findings: RequiredText


class ClinicalNote(BaseModel):
    kind: Literal["Clinical note"]
    assessment: RequiredText
    advice: OptionalText = ""


class Diagnosis(BaseModel):
    kind: Literal["Diagnosis"]
    diagnosis: RequiredText
    code: OptionalText = ""
    notes: OptionalText = ""


class Medicine(BaseModel):
    name: RequiredText
    strength: OptionalText = ""
    dosage: RequiredText
    frequency: RequiredText
    duration: RequiredText
    instructions: OptionalText = ""


class Prescription(BaseModel):
    kind: Literal["Prescription"]
    medicines: list[Medicine] = Field(min_length=1, max_length=32)
    advice: OptionalText = ""


class EntryCreate(BaseModel):
    request_id: uuid.UUID | None = None
    consent_id: uuid.UUID
    details: Consultation | ClinicalNote | Diagnosis | Prescription = Field(
        discriminator="kind"
    )


class DoctorOrder(BaseModel):
    request_id: uuid.UUID | None = None
    consent_id: uuid.UUID
    test_codes: list[str] = Field(min_length=1, max_length=100)
    indication: str = Field(min_length=1, max_length=128)


async def prior_receipt(db, user, data, operation, site=None):
    # The caller already holds the consent row lock. Recheck the grant even on
    # replay and scope each receipt to one clinician, consent, route and site.
    if data.request_id is None:
        return None, {}
    import hmac
    from app.core.config import settings

    body = data.model_dump_json().encode()
    digest = hmac.new(settings.SECRET_KEY.encode(), body, hashlib.sha256).hexdigest()
    key = str(uuid.uuid5(data.request_id, f"{user.id}/{data.consent_id}/{operation}/{site}"))
    prior = await db.scalar(select(AuditEvent.details).where(
        AuditEvent.user_id == user.id, AuditEvent.event_type == operation,
        AuditEvent.details["receipt"].astext == key,
    ).limit(1))
    if prior and prior["payload_mac"] != digest:
        raise HTTPException(409, "Request reference already used with different data.")
    return prior, {"receipt": key, "payload_mac": digest}


async def authorized_grant(db: AsyncSession, user: User, consent_id: uuid.UUID):
    if not user.is_doctor or not user.is_doctor_verified:
        raise HTTPException(
            403, "Verified doctor registration is required for clinical care."
        )
    grant = await db.scalar(
        select(ConsentGrant)
        .where(
            ConsentGrant.id == consent_id,
            ConsentGrant.requesting_doctor_user_id == user.id,
            ConsentGrant.status == ConsentStatus.ACTIVE,
            ConsentGrant.scope == ConsentScope.FULL_HISTORY,
            ConsentGrant.clinical_access.is_(True),
            ConsentGrant.expires_at > datetime.now(timezone.utc),
        )
        .with_for_update()
    )
    if not grant:
        raise HTTPException(
            403, "Active patient permission for clinical care is required."
        )
    return grant


async def set_actor(db: AsyncSession, user: User):
    await db.execute(
        text("SELECT set_config('app.clinical_user', :actor, true)"),
        {"actor": str(user.id)},
    )


@router.post("/doctors/clinical-entries", status_code=201)
async def record_entry(
    data: EntryCreate,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    grant = await authorized_grant(db, user, data.consent_id)
    previous, receipt = await prior_receipt(db, user, data, "CLINICAL_ENTRY_CREATED")
    if previous:
        return {"id": previous["entry_id"]}
    await set_actor(db, user)
    entry = ClinicalEntry(
        consent_id=grant.id,
        kind=data.details.kind,
        encrypted_details=wrap_tenant_dek(
            data.details.model_dump_json().encode(), grant.id
        ),
    )
    db.add(entry)
    await db.flush()
    await record_audit_event(
        db,
        "CLINICAL_ENTRY_CREATED",
        user_id=user.id,
        laboratory_id=grant.disclosing_tenant_id,
        details={"consent_id": str(grant.id), "kind": entry.kind, "entry_id": entry.id, **receipt},
    )
    await db.commit()
    return {"id": entry.id}


async def list_entries(db, user, owner_filter, offset=0, limit=None):
    await set_actor(db, user)
    rows = (
        await db.execute(
            select(ClinicalEntry, User.full_name, GlobalPatient.full_name)
            .join(ConsentGrant, ClinicalEntry.consent_id == ConsentGrant.id)
            .join(User, ConsentGrant.requesting_doctor_user_id == User.id)
            .join(GlobalPatient, ConsentGrant.global_patient_id == GlobalPatient.id)
            .where(owner_filter)
            .order_by(ClinicalEntry.created_at.desc(), ClinicalEntry.id)
            .offset(offset).limit(limit)
        )
    ).all()
    return [
        {
            "id": entry.id,
            "consent_id": entry.consent_id,
            "doctor": doctor,
            "patient": patient,
            "created_at": entry.created_at,
            "details": json.loads(
                unwrap_tenant_dek(entry.encrypted_details, entry.consent_id)
            ),
        }
        for entry, doctor, patient in rows
    ]


@router.get("/patients/me/medical-history")
async def medical_history(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return await list_entries(
        db, user, ConsentGrant.global_patient_id == user.global_patient_id
    )


@router.get("/doctors/clinical-entries")
async def doctor_entries(
    user: User = Depends(require_doctor_session), db: AsyncSession = Depends(get_db),
    consent_id: uuid.UUID | None = None, offset: int = 0, limit: int | None = None,
):
    if offset < 0 or offset > 10000 or limit is not None and not 1 <= limit <= 100:
        raise HTTPException(422, "Invalid history page")
    if not user.is_doctor or not user.is_doctor_verified:
        raise HTTPException(403, "Verified doctor registration is required.")
    active = (
        (ConsentGrant.requesting_doctor_user_id == user.id)
        & (ConsentGrant.status == ConsentStatus.ACTIVE)
        & (ConsentGrant.expires_at > datetime.now(timezone.utc))
        & (ConsentGrant.scope == ConsentScope.FULL_HISTORY)
        & ConsentGrant.clinical_access.is_(True)
    )
    if consent_id is not None:
        grant = await authorized_grant(db, user, consent_id)
        active &= ConsentGrant.id == grant.id
    entries = await list_entries(db, user, active, offset, limit)
    await record_audit_event(db, "DOCTOR_HISTORY_VIEWED", user_id=user.id, details={"count": len(entries)})
    await db.commit()
    return entries


@router.get("/doctors/consents/{consent_id}/catalog")
async def order_catalog(
    consent_id: uuid.UUID,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    grant = await authorized_grant(db, user, consent_id)
    await set_tenant_context(db, grant.disclosing_tenant_id)
    rows = await db.execute(
        select(TestCatalog.id, TestCatalog.name, TestCatalog.code.label("test_code"))
        .where(TestCatalog.is_active.is_(True))
        .order_by(TestCatalog.name)
    )
    return rows.mappings().all()


@router.get("/doctors/consents/{consent_id}/orders")
async def doctor_orders(
    consent_id: uuid.UUID, user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    grant = await authorized_grant(db, user, consent_id)
    await set_tenant_context(db, grant.disclosing_tenant_id)
    orders = (await db.execute(text("""
        SELECT o.id, o.order_number, o.status, o.created_at
        FROM test_orders o JOIN lab_patient_records p ON p.id=o.lab_patient_record_id
        WHERE p.global_patient_id=:patient AND o.tenant_id=:lab
          AND EXISTS (SELECT 1 FROM audit_events a
             WHERE a.event_type='DOCTOR_ORDER_CREATED' AND a.user_id=:actor
               AND a.details->>'order'=o.id::text AND a.details->>'consent_id'=:grant)
        ORDER BY o.created_at DESC LIMIT 50
    """), {"patient": grant.global_patient_id, "lab": grant.disclosing_tenant_id,
           "actor": user.id, "grant": str(grant.id)})).mappings().all()
    await record_audit_event(db, "DOCTOR_ORDERS_VIEWED", user_id=user.id,
                             laboratory_id=grant.disclosing_tenant_id,
                             details={"consent_id": str(grant.id), "count": len(orders)})
    await db.commit()
    return orders


@router.post("/doctors/test-orders", status_code=201)
async def doctor_order(
    data: DoctorOrder,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    grant = await authorized_grant(db, user, data.consent_id)
    previous, receipt = await prior_receipt(db, user, data, "DOCTOR_ORDER_CREATED")
    if previous:
        return {"id": previous["order"], "order_number": previous["reference"]}
    lab_id = grant.disclosing_tenant_id
    await set_tenant_context(db, lab_id)
    records = (
        await db.scalars(
            select(LabPatientRecord.id)
            .where(
                LabPatientRecord.global_patient_id == grant.global_patient_id,
                LabPatientRecord.is_active.is_(True),
            )
            .limit(2)
        )
    ).all()
    if len(records) != 1:
        raise HTTPException(
            409,
            "The laboratory must identify one active patient record for this order.",
        )
    order = await place_order(
        db,
        lab_id,
        OrderCreate(
            lab_patient_record_id=records[0],
            test_codes=data.test_codes,
            referring_doctor=user.full_name,
            clinical_notes=data.indication,
        ),
        commit=False,
    )
    await record_audit_event(
        db, "DOCTOR_ORDER_CREATED", user_id=user.id, laboratory_id=lab_id,
        details={"consent_id": str(grant.id), "order": order.id, "reference": order.order_number, **receipt},
    )
    await db.commit()
    return order
