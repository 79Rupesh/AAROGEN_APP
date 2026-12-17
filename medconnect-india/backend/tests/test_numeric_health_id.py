import asyncio
import secrets
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.crypto import compute_blind_index
from app.core.database import AsyncSessionLocal
from app.models.audit import AuditEvent
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from app.services import health_id_v1
from app.services.otp_service import _mock_provider
from app.services.patient_id_service import PatientIDService, CROCKFORD_ALPHABET, compute_checksum
from session_helpers import issue_test_token


def test_numeric_codec(monkeypatch):
    monkeypatch.setattr(secrets, "randbelow", lambda _: 123)
    card = health_id_v1.generate()
    assert card == "00000000001230" and health_id_v1.valid(card)
    for i, digit in enumerate(card):
        for alternative in set("0123456789") - {digit}:
            assert not health_id_v1.valid(card[:i] + alternative + card[i+1:])
    for invalid in ("", card[:-1], card + "0", card.replace("0", "\uff10"), " " + card):
        assert not health_id_v1.valid(invalid)


@pytest.mark.asyncio
async def test_concurrent_card_requests_reuse_professional_identity(client, monkeypatch):
    email = f"card-{uuid.uuid4().hex}@example.in"
    async with AsyncSessionLocal() as db:
        doctor = User(email=email, password_hash="fixture", full_name="Card User", is_doctor=True, account_type="DOCTOR")
        occupied = GlobalPatient(permanent_patient_id=health_id_v1.generate())
        db.add_all([doctor, occupied])
        await db.commit()
        token = await issue_test_token(doctor.id)
        taken = occupied.permanent_patient_id
    unique = health_id_v1.generate()
    sequence = iter([taken, unique])
    monkeypatch.setattr(PatientIDService, "generate_permanent_patient_id", staticmethod(lambda: next(sequence)))
    headers = {"Authorization": f"Bearer {token}"}
    first, retry = await asyncio.gather(*(client.get("/api/v1/patients/card", headers=headers) for _ in range(2)))
    assert first.status_code == retry.status_code == 200
    assert first.json()["permanent_patient_id"] == retry.json()["permanent_patient_id"] == unique
    async with AsyncSessionLocal() as db:
        patient_id = await db.scalar(select(User.global_patient_id).where(User.email == email))
        assert await db.scalar(select(GlobalPatient.permanent_patient_id).where(GlobalPatient.id == patient_id)) == unique
        assert await db.scalar(select(func.count(AuditEvent.id)).where(
            AuditEvent.event_type == "HEALTH_ID_ISSUED", AuditEvent.user_id == doctor.id)) == 1
        patient = await db.get(GlobalPatient, patient_id)
        with pytest.raises(IntegrityError):
            async with db.begin_nested():
                patient.permanent_patient_id = health_id_v1.generate()
                await db.flush()
        await db.refresh(patient)
        assert patient.permanent_patient_id == unique


@pytest.mark.asyncio
async def test_printed_alias_links_lab_and_requests_consent(client):
    body = "".join(secrets.choice(CROCKFORD_ALPHABET) for _ in range(26))
    old = "MC-P-" + "-".join([body[:5], body[5:10], body[10:15], body[15:20], body[20:], compute_checksum(body)])
    pid = health_id_v1.generate()
    ref = uuid.uuid4().hex
    async with AsyncSessionLocal() as db:
        patient = GlobalPatient(full_name="Card Holder", permanent_patient_id=pid, legacy_patient_id=old)
        staff = User(email=f"{ref}@lab.test", password_hash="fixture", full_name="Reception")
        from app.core.security import hash_password
        doctor = User(email=f"{ref}@doctor.test", password_hash=hash_password("TEST-ONLY-Doctor!23"), full_name="Doctor", is_doctor=True, is_doctor_verified=True)
        lab = Laboratory(name="Test lab", code=ref, license_number="Test")
        db.add_all([patient, staff, doctor, lab])
        await db.flush()
        db.add(LaboratoryMembership(user_id=staff.id, laboratory_id=lab.id, role=LaboratoryRole.RECEPTIONIST))
        await db.commit()
    staff_headers = {"Authorization": f"Bearer {await issue_test_token(staff.id)}"}
    doctor_headers = {"Authorization": f"Bearer {await issue_test_token(doctor.id)}"}
    from session_helpers import activate_test_factor
    await activate_test_factor(client, doctor_headers, "TEST-ONLY-Doctor!23")
    for identity in [old, pid]:
        qr = await client.post("/api/v1/patients/qr/resolve", json={"pid": identity}, headers=staff_headers)
        assert qr.status_code == 200 and qr.json()["permanent_patient_id"] == pid
    denied = await client.post("/api/v1/patients/qr/resolve", json={"pid": old}, headers=doctor_headers)
    assert denied.status_code == 403
    registration = {"full_name": "Card Holder", "permanent_patient_id": old}
    url = f"/api/v1/laboratories/{lab.id}/patients"
    intake = await client.post(url, json=registration, headers=staff_headers)
    assert intake.status_code == 201 and intake.json()["global_patient_id"] == str(patient.id)
    registration["permanent_patient_id"] = pid
    repeated = await client.post(url, json=registration, headers=staff_headers)
    assert repeated.status_code == 201 and repeated.json()["lab_mrn"] == intake.json()["lab_mrn"]
    request = await client.post("/api/v1/doctors/consent-requests", headers=doctor_headers, json={
        "permanent_patient_id": old, "disclosing_laboratory_id": str(lab.id), "purpose": "Review lab results"})
    assert request.status_code == 201 and request.json()["status"] == "PENDING"


@pytest.mark.asyncio
async def test_registration_does_not_duplicate_unresolved_lab_patient(client):
    phone = "+9197" + f"{secrets.randbelow(10**8):08d}"
    blind = compute_blind_index(phone)
    async with AsyncSessionLocal() as db:
        patient = GlobalPatient(blind_index_phone=blind, full_name="Lab Patient", birth_year=1980)
        db.add(patient)
        await db.commit()
    for extra, status in [({}, 409), ({"birth_year": 1980}, 201)]:
        assert (await client.post("/api/v1/patients/otp/request", json={"phone_number": phone})).status_code == 200
        response = await client.post("/api/v1/patients/register", json={
            "full_name": "Lab Patient", "phone_number": phone, "otp_code": _mock_provider.sent_history[-1]["_dev_otp"], **extra})
        assert response.status_code == status
    async with AsyncSessionLocal() as db:
        matches = (await db.scalars(select(GlobalPatient).where(GlobalPatient.blind_index_phone == blind))).all()
        assert len(matches) == 1 and matches[0].id == patient.id
        assert matches[0].permanent_patient_id == response.json()["permanent_patient_id"]
    assert (await client.post("/api/v1/patients/otp/request", json={"phone_number": phone, "purpose": "ID_RECOVERY"})).status_code == 200
    recovery = await client.post("/api/v1/patients/recover", json={
        "phone_number": phone, "otp_code": _mock_provider.sent_history[-1]["_dev_otp"],
        "legal_name_challenge": "Different Name", "birth_year_challenge": 1980})
    assert recovery.status_code == 200 and not recovery.json()["found"]
