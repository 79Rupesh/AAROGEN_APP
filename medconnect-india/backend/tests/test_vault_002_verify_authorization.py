from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import select
import pytest

from app.models.auth import UserSession
from app.phr.app import _set_patient_rls
from app.phr.models import PHRConsentGrant
from test_vault_002_api import api, DATA  # noqa: F401
from vault_fixtures import vault_env, headers  # noqa: F401


@pytest.mark.asyncio
async def test_grants_bind_real_session_document_and_current_consent_purpose(api):  # noqa: F811
    doc = (await api.upload()).json()["document_id"]
    other_doc = (await api.upload()).json()["document_id"]
    cid = await api.consent(api.doctor, "DOCTOR")
    token = (await api.grant(doc, api.dh)).json()["token"]
    async with api.sf() as s:
        second_session = await headers(s, api.doctor)
        await s.commit()
    assert (await api.download(doc, token, second_session)).status_code == 403
    assert (await api.download(other_doc, token, api.dh)).status_code == 403
    assert (
        await api.client.delete(api.root + "/documents/" + doc, headers=api.oh)
    ).status_code == 403
    async with api.sf() as s:
        await _set_patient_rls(s, api.patient.id)
        consent = await s.get(PHRConsentGrant, UUID(cid))
        consent.purpose = "New synthetic purpose"
        await s.commit()
    assert (await api.download(doc, token, api.dh)).status_code == 403
    fresh = (await api.grant(doc, api.dh)).json()["token"]
    assert (await api.download(doc, fresh, api.dh)).content == DATA
    assert (await api.download(doc, fresh, api.dh)).status_code == 403


@pytest.mark.asyncio
async def test_expired_session_and_unrelated_patient_path(api):  # noqa: F811
    doc = (await api.upload()).json()["document_id"]
    token = (await api.grant(doc)).json()["token"]
    response = await api.client.get(
        f"/phr/patients/{uuid4()}/documents/{doc}/download",
        headers={**api.ph, "X-Document-Token": token},
    )
    assert response.status_code == 404 and DATA not in response.content
    async with api.sf() as s:
        session = (
            await s.scalars(
                select(UserSession).where(UserSession.user_id == api.owner.id)
            )
        ).one()
        session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        await s.commit()
    assert (await api.download(doc, token)).status_code == 401


@pytest.mark.asyncio
async def test_patient_upload_cannot_be_amended_as_a_doctor_source(api):  # noqa: F811
    upload = (await api.upload()).json()
    await api.consent(api.doctor, "DOCTOR")
    r = await api.client.post(
        api.root + "/records/doctor",
        headers=api.dh,
        json={
            "category": "PRESCRIPTION",
            "title": "Synthetic amendment",
            "amend_record_id": upload["record_id"],
        },
    )
    assert r.status_code == 403
    assert (
        await api.download(
            upload["document_id"],
            (await api.grant(upload["document_id"])).json()["token"],
        )
    ).content == DATA


@pytest.mark.asyncio
async def test_use_of_expired_v2_grant_is_denied_before_read(api, monkeypatch):  # noqa: F811
    from types import SimpleNamespace
    from app.phr import grants

    doc = (await api.upload()).json()["document_id"]
    token = (await api.grant(doc)).json()["token"]
    expiry = int(token.split(".")[1])
    monkeypatch.setattr(grants, "time", SimpleNamespace(time=lambda: expiry))
    store = api.svc.stores[api.patient.id]
    reads = []
    store.on_read = lambda: reads.append(True)
    assert (await api.download(doc, token)).status_code == 403 and reads == []
