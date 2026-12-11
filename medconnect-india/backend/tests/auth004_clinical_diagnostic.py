"""Independent clinical regression diagnostic, invoked explicitly by --auth004."""

from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.core.logging import redact_sensitive_text
from app.models.audit import AuditEvent
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from branch_test_support import sandbox_urls
from session_helpers import issue_test_token


@pytest.mark.asyncio
async def test_critical_alert_acknowledgement_preserves_structured_reference(client):
    sandbox_urls()
    async with AsyncSessionLocal() as db:
        lab = Laboratory(
            name="Diagnostic fixture", code=uuid4().hex, license_number="fixture"
        )
        user = User(
            email=f"{uuid4().hex}@example.in",
            full_name="Diagnostic staff",
            password_hash="unused",
        )
        db.add_all([lab, user])
        await db.flush()
        db.add(
            LaboratoryMembership(
                laboratory_id=lab.id, user_id=user.id, role=LaboratoryRole.TECHNICIAN
            )
        )
        # Two valid identifiers differing only in their synthetic terminal component.
        control = UUID("aaaaaaaa-bbbb-4ccc-8ddd-abcdefabcdef")
        candidate = UUID("aaaaaaaa-bbbb-4ccc-8ddd-ab6789123456")
        for alert in (control, candidate):
            db.add(
                AuditEvent(
                    id=alert,
                    laboratory_id=lab.id,
                    event_type="CRITICAL_VALUE_ALERT",
                    details={},
                )
            )
        await db.commit()
        lab_id, user_id = lab.id, user.id
    headers = {"Authorization": "Bearer " + await issue_test_token(str(user_id))}
    feed = f"/api/v1/laboratories/{lab_id}/critical-alerts"
    for alert in (control, candidate):
        response = await client.post(f"{feed}/{alert}/acknowledge", headers=headers)
        assert response.status_code == 200 and response.json()["acknowledged"]
    observed = {
        row["id"]: row["acknowledged"]
        for row in (await client.get(feed, headers=headers)).json()
    }
    assert observed[str(control)]
    async with AsyncSessionLocal() as db:
        details = await db.scalars(
            select(AuditEvent.details).where(
                AuditEvent.laboratory_id == lab_id,
                AuditEvent.event_type == "CRITICAL_ALERT_ACK",
            )
        )
        references = {entry["alert"] for entry in details}
    stored = redact_sensitive_text(str(candidate))
    print(
        f"Clinical control acknowledged={observed[str(control)]}, candidate acknowledged={observed[str(candidate)]}, "
        f"candidate audit reference matches UUID={str(candidate) in references}, matches redactor={stored in references}"
    )
    assert observed[str(candidate)], (
        "The accepted acknowledgement must remain visible on its source alert"
    )
