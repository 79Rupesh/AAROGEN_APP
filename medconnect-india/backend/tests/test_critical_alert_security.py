"""Negative security and structured-reference tests for critical alert acknowledgement."""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.logging import redact_sensitive_text
from app.core.security import create_access_token, generate_secure_token, hash_token
from app.models.audit import AuditEvent
from app.models.auth import UserSession
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.user import User
from app.services.audit import record_audit_event
from branch_test_support import sandbox_urls
from session_helpers import issue_test_token


@pytest.mark.asyncio
async def test_redactor_preserves_uuids_and_redacts_phones():
    uuid_phone_suffix = "aaaaaaaa-bbbb-4ccc-8ddd-ab6789123456"
    uuid_numeric_node = "aaaaaaaa-bbbb-4ccc-8ddd-234567890123"
    assert redact_sensitive_text(uuid_phone_suffix) == uuid_phone_suffix
    assert redact_sensitive_text("Patient phone +91 9876543210 and 9876543210") == (
        "Patient phone [REDACTED_PHONE] and [REDACTED_PHONE]"
    )
    async with AsyncSessionLocal() as db:
        ev = await record_audit_event(
            db,
            "CRITICAL_ALERT_ACK",
            details={"alert": uuid_numeric_node, "note": "Call 9876543210"},
        )
        assert ev.details["alert"] == uuid_numeric_node
        assert ev.details["note"] == "Call [REDACTED_PHONE]"
        await db.rollback()


@pytest.mark.asyncio
async def test_critical_alert_negative_security_and_isolation(client):
    sandbox_urls()
    now = datetime.now(timezone.utc)
    alert_a = UUID(f"{uuid4().hex[:8]}-{uuid4().hex[:4]}-4{uuid4().hex[:3]}-8{uuid4().hex[:3]}-ab6789123456")
    alert_b = UUID(f"{uuid4().hex[:8]}-{uuid4().hex[:4]}-4{uuid4().hex[:3]}-8{uuid4().hex[:3]}-ab7890123456")

    async with AsyncSessionLocal() as db:
        lab_a = Laboratory(name="CritLab A", code=uuid4().hex, license_number="LIC-CA")
        lab_b = Laboratory(name="CritLab B", code=uuid4().hex, license_number="LIC-CB")
        tech_a = User(email=f"ta_{uuid4().hex[:8]}@example.com", full_name="Tech A", password_hash="unused", is_active=True)
        recep_a = User(email=f"ra_{uuid4().hex[:8]}@example.com", full_name="Recep A", password_hash="unused", is_active=True)
        inactive_a = User(email=f"ia_{uuid4().hex[:8]}@example.com", full_name="Inactive A", password_hash="unused", is_active=False)
        tech_b = User(email=f"tb_{uuid4().hex[:8]}@example.com", full_name="Tech B", password_hash="unused", is_active=True)
        db.add_all([lab_a, lab_b, tech_a, recep_a, inactive_a, tech_b])
        await db.flush()

        db.add_all([
            LaboratoryMembership(laboratory_id=lab_a.id, user_id=tech_a.id, role=LaboratoryRole.TECHNICIAN, is_active=True),
            LaboratoryMembership(laboratory_id=lab_a.id, user_id=recep_a.id, role=LaboratoryRole.RECEPTIONIST, is_active=True),
            LaboratoryMembership(laboratory_id=lab_a.id, user_id=inactive_a.id, role=LaboratoryRole.TECHNICIAN, is_active=True),
            LaboratoryMembership(laboratory_id=lab_b.id, user_id=tech_b.id, role=LaboratoryRole.TECHNICIAN, is_active=True),
            AuditEvent(id=alert_a, laboratory_id=lab_a.id, event_type="CRITICAL_VALUE_ALERT", details={"patient": "P-A"}),
            AuditEvent(id=alert_b, laboratory_id=lab_b.id, event_type="CRITICAL_VALUE_ALERT", details={"patient": "P-B"}),
        ])
        expired_sess = UserSession(
            user_id=tech_a.id,
            session_token_hash=hash_token(generate_secure_token()),
            expires_at=now - timedelta(minutes=5),
        )
        revoked_sess = UserSession(
            user_id=tech_a.id,
            session_token_hash=hash_token(generate_secure_token()),
            expires_at=now + timedelta(hours=1),
            is_revoked=True,
        )
        db.add_all([expired_sess, revoked_sess])
        await db.commit()
        lab_a_id, lab_b_id = lab_a.id, lab_b.id
        tech_a_id, recep_a_id, inactive_a_id, tech_b_id = tech_a.id, recep_a.id, inactive_a.id, tech_b.id
        expired_sid, revoked_sid = expired_sess.id, revoked_sess.id

    tech_a_hdr = {"Authorization": "Bearer " + await issue_test_token(str(tech_a_id))}
    recep_a_hdr = {"Authorization": "Bearer " + await issue_test_token(str(recep_a_id))}
    inactive_hdr = {"Authorization": "Bearer " + await issue_test_token(str(inactive_a_id))}
    tech_b_hdr = {"Authorization": "Bearer " + await issue_test_token(str(tech_b_id))}
    expired_hdr = {"Authorization": "Bearer " + create_access_token(str(tech_a_id), {"session_id": str(expired_sid)})}
    revoked_hdr = {"Authorization": "Bearer " + create_access_token(str(tech_a_id), {"session_id": str(revoked_sid)})}

    # 1. Receptionist lacks REVIEW_RESULT -> 403
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=recep_a_hdr)).status_code == 403
    # 2. Cross-lab tech cannot acknowledge Lab A alert -> 403
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=tech_b_hdr)).status_code == 403
    # 3. Lab A tech cannot acknowledge Lab B alert under Lab A path -> 404
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_b}/acknowledge", headers=tech_a_hdr)).status_code == 404
    # 4. Missing alert -> 404; invalid UUID -> 422
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{uuid4()}/acknowledge", headers=tech_a_hdr)).status_code == 404
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/not-a-uuid/acknowledge", headers=tech_a_hdr)).status_code == 422
    # 5. Inactive user, expired session, revoked session -> 401/403
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=inactive_hdr)).status_code in (401, 403)
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=expired_hdr)).status_code in (401, 403)
    assert (await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=revoked_hdr)).status_code in (401, 403)

    # 6. Authorized ack + duplicate ack idempotency + Lab B alert untouched
    ok1 = await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=tech_a_hdr)
    ok2 = await client.post(f"/api/v1/laboratories/{lab_a_id}/critical-alerts/{alert_a}/acknowledge", headers=tech_a_hdr)
    assert ok1.status_code == 200 and ok1.json()["acknowledged"] is True
    assert ok2.status_code == 200 and ok2.json()["acknowledged"] is True

    async with AsyncSessionLocal() as db:
        acks_a = (await db.scalars(
            select(AuditEvent).where(AuditEvent.laboratory_id == lab_a_id, AuditEvent.event_type == "CRITICAL_ALERT_ACK")
        )).all()
        assert len(acks_a) == 1
        assert acks_a[0].details["alert"] == str(alert_a)
        acks_b = (await db.scalars(
            select(AuditEvent).where(AuditEvent.laboratory_id == lab_b_id, AuditEvent.event_type == "CRITICAL_ALERT_ACK")
        )).all()
        assert len(acks_b) == 0
