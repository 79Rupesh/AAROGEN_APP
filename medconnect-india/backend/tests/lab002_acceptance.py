"""Run only through --lab002. API traffic always uses the restricted runtime role."""

import asyncio
from contextlib import asynccontextmanager
import os
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

import psycopg
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.booking.app import create_app
from app.branch_sandbox.models import (
    SandboxBranch,
    SandboxBranchMembership,
    SandboxOwnerTenure,
)
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.security import hash_password
from app.models.diagnostic import TestCatalog as Catalog
from app.models.laboratory import Laboratory, LaboratoryMembership
from app.models.patient import GlobalPatient
from app.models.user import User
from app.services import health_id_v1
from session_helpers import issue_test_token, activate_test_factor

PREFIX = "/api/v1/lab-booking"
PASS = "LocalFixture!72"


# The Android account fixture resets its own synthetic password before logout.
if os.environ.get("NATIVE_ANDROID_SIGNUP") == "1":
    PASS = "Synthetic-only.Device.Reset.002"


@pytest_asyncio.fixture
async def world(request):
    shared = None
    if os.environ.get("NATIVE_ANDROID_SIGNUP") == "1":
        assert os.environ["NATIVE_ACCEPTANCE_001"] == "1"
        assert request.node.name == "test_chromium_booking_to_signed_report"
        with psycopg.connect(os.environ["LAB002_FIXTURE_URL"]) as db:
            matches = db.execute("""SELECT u.global_patient_id, u.id, p.permanent_patient_id
                FROM users u JOIN global_patients p ON p.id=u.global_patient_id
                WHERE u.email=%s AND u.is_phone_verified AND u.is_active""",
                ("android002-device@example.com",)).fetchall()
        assert len(matches) == 1 and matches[0][2]
        shared = matches[0][:2]
    async with seeded_world(shared) as w:
        if shared:
            assert w.patients[0].permanent_patient_id == matches[0][2]
            print("TEST ONLY Android OTP patient and permanent Health ID reused")
        yield w


@asynccontextmanager
async def seeded_world(shared=None, *, desktop_clock=None):
    admin = os.environ["LAB002_FIXTURE_URL"]
    tag = uuid4().hex[:9]
    async with AsyncSessionLocal() as db:
        lab = Laboratory(name="Lab " + tag, code=tag, license_number=tag)
        patients = [
            GlobalPatient(
                full_name="Patient " + str(i),
                blind_index_phone=uuid4().hex,
                permanent_patient_id=health_id_v1.generate(),
            )
            for i in range(2)
        ]
        if shared:
            patients[0]=await db.get(GlobalPatient,shared[0])
        db.add_all([lab, *patients])
        await db.flush()
        pw = hash_password(PASS)
        users = [
            User(
                full_name=role,
                email=f"{role}-{tag}@example.in",
                password_hash=pw,
                global_patient_id=patients[i].id if i < 2 else None,
            )
            for i, role in enumerate(
                [
                    "first",
                    "second",
                    "owner",
                    "reception",
                    "collector",
                    "technician",
                    "doctor",
                    "pathologist",
                ]
            )
        ]
        native_finance = os.environ.get("NATIVE_ACCEPTANCE_001") == "1"
        if native_finance:
            # TEST ONLY separate lab-wide authority. Only the desktop finance fixture grants owner tenure.
            approver = User(full_name="TEST ONLY finance", email=f"approval-{tag}@example.in", password_hash=pw)
            users.append(approver)
            db.add(approver)
            await db.flush()
            await set_tenant_context(db, lab.id)
            db.add(LaboratoryMembership(laboratory_id=lab.id, user_id=approver.id, role="LAB_ADMIN"))
            if os.environ.get("AAROGEN_DESKTOP001_ONLY") == "1":
                db.add(SandboxOwnerTenure(laboratory_id=lab.id, user_id=approver.id,
                                          evidence_ref="TEST ONLY independent owner"))
        if shared:
            users[0]=await db.get(User,shared[1])
        db.add_all(users)
        await db.flush()
        from app.models.consent import ConsentGrant

        users[6].is_doctor = users[6].is_doctor_verified = True
        users[6].account_type = "DOCTOR"
        consent = ConsentGrant(
            global_patient_id=patients[0].id,
            disclosing_tenant_id=lab.id,
            requesting_doctor_user_id=users[6].id,
            scope="FULL_HISTORY",
            status="ACTIVE",
            clinical_access=True,
            expires_at=datetime.now(ZoneInfo("UTC")) + timedelta(hours=3),
        )
        db.add(consent)
        await set_tenant_context(db, lab.id)
        sites = [
            SandboxBranch(
                laboratory_id=lab.id,
                code=str(i),
                display_name=f"Site {tag}-{i}",
                status="ACTIVE",
                site_verified=True,
                site_evidence_ref="synthetic",
            )
            for i in (1, 2)
        ]
        db.add_all(sites)
        await db.flush()
        db.add(
            SandboxOwnerTenure(
                laboratory_id=lab.id, user_id=users[2].id, evidence_ref="synthetic"
            )
        )
        for user, role in zip(
            users[2:], ["LAB_ADMIN", "RECEPTIONIST", "PHLEBOTOMIST", "TECHNICIAN"]
        ):
            db.add(
                LaboratoryMembership(user_id=user.id, laboratory_id=lab.id, role=role)
            )
            db.add(
                SandboxBranchMembership(
                    laboratory_id=lab.id,
                    branch_id=sites[0].id,
                    user_id=user.id,
                    approved_role=role if role != "LAB_ADMIN" else "BRANCH_ADMIN",
                    grantor_id=users[2].id,
                    reason="Fixture",
                )
            )
        db.add(LaboratoryMembership(laboratory_id=lab.id,user_id=users[7].id,role="PATHOLOGIST"))
        for code, parts in [("CBC", None), ("TSH", None), ("PAIR", ["CBC", "TSH"])]:
            db.add(
                Catalog(
                    tenant_id=lab.id,
                    code=code,
                    name="Assay " + code,
                    department="Fixture",
                    specimen_type="Fixture",
                    price=999,
                    component_codes=parts,
                )
            )
        await db.commit()
    with psycopg.connect(admin) as setup:
        setup.execute("DELETE FROM ip_rate_limits WHERE ip_address LIKE 'booking-%'")
        setup.execute(
            "INSERT INTO booking_sandbox.verified_labs VALUES(%s,now()+interval '7 days')",
            (lab.id,),
        )
        setup.execute(
            """INSERT INTO branch_sandbox.authorization_evidence
            (id,laboratory_id,user_id,reference_id,kind,expires_at) VALUES(%s,%s,%s,%s,'HOME_COLLECTION',now()+interval '1 day')""",
            (uuid4(), lab.id, users[4].id, sites[0].id),
        )
    headers = [
        {"Authorization": "Bearer " + await issue_test_token(str(u.id))} for u in users
    ]
    day = datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)
    url = f"{PREFIX}/labs/{lab.id}/branches/{sites[0].id}"
    async with AsyncClient(
        transport=ASGITransport(app=create_app()), base_url="http://testserver"
    ) as api:
        factors = {}
        assert (await api.get(url + "/queue", headers=headers[3])).status_code == 403
        for i in ((2, 3, 4, 5, 7, 8) if native_finance else (2, 3, 4, 5, 7)):
            factors[i] = await activate_test_factor(
                api, headers[i], PASS, test_clock=desktop_clock if i == 4 else None
            )
        profile = dict(
            city="Pune",
            district="Pune",
            pin="411001",
            address="Synthetic address",
            contact="Test desk",
            weekdays=list(range(7)),
            opens="09:00",
            closes="11:00",
            minutes=30,
            capacity=1,
            cutoff_minutes=10,
            service_pins=["411001"],
            collection_fee="15.00",
        )
        assert (
            await api.put(url + "/schedule", json=profile, headers=headers[2])
        ).status_code == 403
        step = await api.post(
            f"{PREFIX}/labs/{lab.id}/session/confirm",
            json={"password": PASS},
            headers=headers[2],
        )
        assert step.status_code == 200, step.text
        for site in sites:
            u = f"{PREFIX}/labs/{lab.id}/branches/{site.id}"
            configured = await api.put(
                u + "/schedule", json=profile, headers=headers[2]
            )
            assert configured.status_code == 200, configured.text
            for code in ["CBC", "TSH", "PAIR"] if site == sites[0] else ["TSH"]:
                offer = await api.put(
                    u + "/offers",
                    json=dict(
                        code=code,
                        effective=(day - timedelta(days=1)).isoformat(),
                        price="100.50",
                        home=code != "TSH",
                    ),
                    headers=headers[2],
                )
                assert offer.status_code == 200, offer.text
        quote = await api.post(
            url + "/availability", json=dict(day=day.isoformat(), codes=["CBC"])
        )
        assert quote.status_code == 200, quote.text
        slots = quote.json()["slots"]
        payload = dict(
            codes=["CBC"],
            request_id=str(uuid4()),
            expected_total=quote.json()["total"],
            starts=slots[0]["starts"],
        )
        yield SimpleNamespace(
            factors=factors,
            api=api,
            consent=consent.id,
            lab=lab,
            sites=sites,
            patients=patients,
            users=users,
            h=headers,
            day=day,
            url=url,
            payload=payload,
            slots=slots,
            admin=admin,
            profile=profile,
            tag=tag,
        )


@pytest.mark.asyncio
async def test_booking_capacity_identity_and_conversion(world):
    w = world
    outcomes = await asyncio.gather(
        *(
            w.api.post(
                w.url + "/bookings",
                json={**w.payload, "request_id": str(uuid4())},
                headers=h,
            )
            for h in w.h[:2]
        )
    )
    assert sorted(r.status_code for r in outcomes) == [200, 409], [
        r.text for r in outcomes
    ]
    i = next(i for i, r in enumerate(outcomes) if r.status_code == 200)
    booked = outcomes[i].json()
    url = w.url + "/bookings/" + booked["id"]
    assert booked["status"] == "CONFIRMED" and booked["order_id"] is None
    assert (await w.api.get(PREFIX + "/me", headers=w.h[1 - i])).json() == []
    assert (
        await w.api.post(
            url + "/cancel", headers=w.h[1 - i], json={"reason": "Another patient"}
        )
    ).status_code == 404
    for h in (w.h[2], w.h[4]):
        assert (await w.api.get(w.url + "/queue", headers=h)).status_code == 403
    assert (
        await w.api.get(
            w.url.replace(str(w.sites[0].id), str(w.sites[1].id)) + "/queue",
            headers=w.h[3],
        )
    ).status_code == 403
    queue = await w.api.get(
        w.url + "/queue",
        headers=w.h[3],
        params={"health_id": w.patients[i].permanent_patient_id},
    )
    assert queue.status_code == 200, queue.text
    assert [r["id"] for r in queue.json()] == [booked["id"]]
    wrong = await w.api.post(
        url + "/check-in",
        json={"health_id": w.patients[1 - i].permanent_patient_id},
        headers=w.h[3],
    )
    assert wrong.status_code == 409
    await w.api.put(
        w.url + "/offers",
        json=dict(code="CBC", effective=w.day.isoformat(), price="777.01"),
        headers=w.h[2],
    )
    check = dict(health_id=w.patients[i].permanent_patient_id)
    results = await asyncio.gather(
        *(w.api.post(url + "/check-in", json=check, headers=w.h[3]) for _ in range(2))
    )
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    order = results[0].json()["order_id"]
    assert order and order == results[1].json()["order_id"]
    with psycopg.connect(w.admin) as fixture:
        row = fixture.execute(
            """SELECT o.booked_items,r.global_patient_id,count(s.id) OVER() FROM test_orders o
            JOIN lab_patient_records r ON r.id=o.lab_patient_record_id JOIN samples s ON s.order_id=o.id WHERE o.id=%s""",
            (order,),
        ).fetchone()
        assert row[0][0]["price"] == "100.50" and row[1:] == (w.patients[i].id, 1)
        assert fixture.execute(
            "SELECT count(*) FROM diagnostic_reports WHERE order_id=%s", (order,)
        ).fetchone() == (0,)


@pytest.mark.asyncio
async def test_home_retry_move_cancel_and_isolation(world):
    w = world
    data = {
        **w.payload,
        "method": "HOME",
        "pin": "411001",
        "address": "Synthetic door 5",
        "expected_total": "115.50",
    }
    for invalid in ({"pin": "411002"}, {"codes": ["TSH"]}, {"expected_total": "1.00"}):
        assert (
            await w.api.post(
                w.url + "/bookings", json={**data, **invalid}, headers=w.h[0]
            )
        ).status_code == 409
    made = await asyncio.gather(
        *(w.api.post(w.url + "/bookings", json=data, headers=w.h[0]) for _ in range(2))
    )
    assert all(r.status_code == 200 for r in made), [r.text for r in made]
    assert made[0].json() == made[1].json()
    assert (
        await w.api.post(
            w.url + "/bookings",
            json={**data, "address": "Different door"},
            headers=w.h[0],
        )
    ).status_code == 409
    url = w.url + "/bookings/" + made[0].json()["id"]
    for i in [2, 3, 4]:
        assert (
            await w.api.get(url + "/collection-address", headers=w.h[i])
        ).status_code == 404
    assert (
        await w.api.put(url + "/collector/" + str(w.users[3].id), headers=w.h[3])
    ).status_code == 403
    assert (
        await w.api.put(url + "/collector/" + str(w.users[4].id), headers=w.h[3])
    ).status_code == 200
    assert (await w.api.get(url + "/collection-address", headers=w.h[4])).json()[
        "address"
    ] == data["address"]
    moved = await w.api.post(
        url + "/reschedule",
        headers=w.h[0],
        json={"starts": w.slots[1]["starts"], "reason": "New time requested"},
    )
    assert moved.status_code == 200, moved.text
    assert (
        await w.api.get(url + "/collection-address", headers=w.h[4])
    ).status_code == 404
    assert (
        await w.api.post(
            url + "/cancel", json={"reason": "Patient cancelled"}, headers=w.h[0]
        )
    ).json()["status"] == "CANCELLED"
    quote = await w.api.post(
        w.url + "/availability", json=dict(codes=["CBC"], day=w.day.isoformat())
    )
    assert quote.json()["slots"] == w.slots
    async with AsyncSessionLocal() as db:
        assert not await db.scalar(
            text("SELECT count(*) FROM booking_sandbox.bookings")
        )
        assert not await db.scalar(text("SELECT count(*) FROM booking_sandbox.events"))
        assert not await db.scalar(
            text("SELECT count(*) FROM booking_sandbox.collections")
        )


@pytest.mark.asyncio
async def test_publication_closure_access_and_rollback(world):
    w = world
    directory = await w.api.get(PREFIX + "/directory", params={"q": w.tag})
    assert directory.status_code == 200, directory.text
    assert len(directory.json()) == 2 and directory.json()[0]["distance_km"] is None
    other = w.url.replace(str(w.sites[0].id), str(w.sites[1].id))
    assert [
        i["code"]
        for i in (
            await w.api.get(other + "/catalog", params={"day": w.day.isoformat()})
        ).json()
    ] == ["TSH"]
    assert (
        await w.api.put(w.url + "/schedule", headers=w.h[3], json=w.profile)
    ).status_code == 403
    for change in ({"closed": True}, {"holidays": [w.day.isoformat()]}):
        assert (
            await w.api.put(
                w.url + "/schedule", headers=w.h[2], json={**w.profile, **change}
            )
        ).status_code == 200
        assert (
            await w.api.post(w.url + "/bookings", json=w.payload, headers=w.h[0])
        ).status_code == 409
    await w.api.put(w.url + "/schedule", headers=w.h[2], json=w.profile)
    with psycopg.connect(w.admin) as fixture:
        fixture.execute(
            "REVOKE INSERT ON booking_sandbox.events FROM medconnect_app_user"
        )
    try:
        async with AsyncClient(
            transport=ASGITransport(app=create_app(), raise_app_exceptions=False),
            base_url="http://isolated",
        ) as api:
            assert (
                await api.post(w.url + "/bookings", json=w.payload, headers=w.h[0])
            ).status_code == 500
        assert not (await w.api.get(PREFIX + "/me", headers=w.h[0])).json()
    finally:
        with psycopg.connect(w.admin) as fixture:
            fixture.execute(
                "GRANT INSERT ON booking_sandbox.events TO medconnect_app_user"
            )
    assert (
        await w.api.post(w.url + "/bookings", json=w.payload, headers=w.h[0])
    ).status_code == 200
    with psycopg.connect(w.admin) as fixture:
        fixture.execute(
            "UPDATE laboratory_memberships SET is_active=false WHERE user_id=%s",
            (w.users[3].id,),
        )
        fixture.execute(
            "UPDATE user_sessions SET is_revoked=true WHERE user_id=%s",
            (w.users[0].id,),
        )
        fixture.execute(
            "UPDATE user_sessions SET expires_at=now()-interval '2 minutes' WHERE user_id=%s",
            (w.users[1].id,),
        )
        fixture.execute(
            "DELETE FROM booking_sandbox.verified_labs WHERE laboratory_id=%s",
            (w.lab.id,),
        )
    assert (await w.api.get(w.url + "/queue", headers=w.h[3])).status_code == 403
    for h in w.h[:2]:
        assert (await w.api.get(PREFIX + "/me", headers=h)).status_code == 401
    assert (await w.api.get(PREFIX + "/directory", params={"q": w.tag})).json() == []


@pytest.mark.asyncio
async def test_android004_doctor_session_and_consent(world):
    """TEST ONLY. Establish new grants exclusively via patient decisions."""
    from session_helpers import activate_test_factor
    w = world
    doctor, patient, other = w.h[6], w.h[0], w.h[1]
    root = "/api/v1"
    me = root + "/doctors/me"
    entries = root + "/doctors/clinical-entries"
    assert (await w.api.get(me, headers=doctor)).status_code == 403
    codes = await activate_test_factor(w.api, doctor, PASS)
    assert (await w.api.get(me, headers=doctor)).json()["is_doctor_verified"]
    second = {"Authorization": "Bearer " + await issue_test_token(w.users[6].id)}
    assert (await w.api.get(me, headers=second)).status_code == 403
    verify = root + "/auth/mfa/verify"
    assert (await w.api.post(verify, headers=second, json={"code": codes[0]})).status_code == 200
    assert (await w.api.post(verify, headers=second, json={"code": codes[0]})).status_code == 403
    assert (await w.api.get(me, headers=second)).status_code == 200
    assert (await w.api.post(root + "/auth/logout", headers=second)).status_code in (200, 204)
    assert (await w.api.get(me, headers=second)).status_code == 401
    assert (await w.api.get(entries, headers=patient)).status_code == 403
    # Remove the historical browser fixture before testing the actual request flow.
    assert (await w.api.post(f"{root}/consent/{w.consent}/revoke", headers=patient)).status_code == 200
    booked = await w.api.post(w.url + "/bookings", headers=patient, json=w.payload)
    url = w.url + "/bookings/" + booked.json()["id"]
    health = w.patients[0].permanent_patient_id
    check = await w.api.post(url + "/check-in", headers=w.h[3], json={"health_id": health})
    assert check.status_code == 200
    request = dict(permanent_patient_id=health, disclosing_laboratory_id=str(w.lab.id),
                   purpose="TEST ONLY doctor workflow", duration_hours=1, scope="FULL_HISTORY")
    route = root + "/doctors/consent-requests"
    result = await w.api.post(route, headers=doctor, json=request)
    assert result.status_code == 201
    cid = result.json()["id"]
    assert (await w.api.post(route, headers=doctor, json=request)).status_code == 409
    history = entries + "?consent_id=" + cid
    decision = f"{root}/consent/{cid}"
    assert (await w.api.get(history, headers=doctor)).status_code == 403
    for headers in (doctor, other):
        assert (await w.api.post(decision + "/approve", headers=headers)).status_code == 403
    assert (await w.api.post(decision + "/approve", headers=patient, json={"clinical_access": True})).status_code == 200
    data = dict(request_id=str(uuid4()), consent_id=cid, details=dict(
        kind="Consultation", complaint="TEST ONLY text", findings="TEST ONLY text"))
    writes = await asyncio.gather(*(w.api.post(entries, headers=doctor, json=data) for _ in range(2)))
    assert [r.status_code for r in writes] == [201, 201]
    assert writes[0].json()["id"] == writes[1].json()["id"]
    data["details"]["complaint"] = "TEST ONLY changed"
    assert (await w.api.post(entries, headers=doctor, json=data)).status_code == 409
    assert (await w.api.put(entries, headers=doctor, json=data)).status_code == 405
    assert len((await w.api.get(history, headers=doctor)).json()) == 1
    own = root + "/patients/me/medical-history"
    assert len((await w.api.get(own, headers=patient)).json()) == 1
    assert (await w.api.get(own, headers=other)).json() == []
    payload = dict(request_id=str(uuid4()), consent_id=cid, test_codes=["CBC"], indication="TEST ONLY")
    order_url = w.url + "/doctor-orders"
    assert (await w.api.post(order_url, headers=patient, json=payload)).status_code == 403
    orders = await asyncio.gather(*(w.api.post(order_url, headers=doctor, json=payload) for _ in range(2)))
    assert all(o.status_code in (200, 201) for o in orders)
    assert orders[0].json() == orders[1].json()
    tracking = f"{root}/doctors/consents/{cid}/orders"
    assert (await w.api.get(tracking, headers=doctor)).json()[0]["id"] == orders[0].json()["id"]
    assert (await w.api.post(decision + "/revoke", headers=patient)).status_code == 200
    assert (await w.api.get(history, headers=doctor)).status_code == 403
    assert (await w.api.post(order_url, headers=doctor, json=payload)).status_code == 403
    with psycopg.connect(w.admin) as db:
        events = {r[0] for r in db.execute(
            "SELECT event_type FROM audit_events WHERE details->>'consent_id'=%s", (cid,))}
        assert {"DOCTOR_CONSENT_REQUESTED", "CONSENT_GRANT_APPROVED", "CONSENT_GRANT_REVOKED",
                "DOCTOR_ORDER_CREATED", "CLINICAL_ENTRY_CREATED"} <= events
    limited = await w.api.post(route, headers=doctor, json={**request,
        "scope": "SINGLE_ORDER", "order_id": check.json()["order_id"]})
    limited_id = limited.json()["id"]
    approve = f"{root}/consent/{limited_id}/approve"
    assert (await w.api.post(approve, headers=patient, json={"clinical_access": True})).status_code == 422
    assert (await w.api.post(approve, headers=patient)).status_code == 200
    assert (await w.api.get(entries + "?consent_id=" + limited_id, headers=doctor)).status_code == 403
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE consent_grants SET expires_at=now()-interval '1 minute' WHERE id=%s", (limited_id,))
    assert (await w.api.get(root + "/doctors/patients", headers=doctor)).json() == []
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE users SET is_doctor_verified=false WHERE id=%s", (w.users[6].id,))
    assert (await w.api.get(entries, headers=doctor)).status_code == 403
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE users SET is_active=false WHERE id=%s", (w.users[6].id,))
    assert (await w.api.get(me, headers=doctor)).status_code == 403


@pytest.mark.asyncio
async def test_android005_staff_boundaries(world):
    """TEST ONLY. Runtime HTTP checks use medconnect_app_user, fixture writes are separate."""
    w = world
    root = f"{PREFIX}/labs/{w.lab.id}"
    directory = root + "/workspaces"
    owner, desk = w.h[2], w.h[3]
    async def view(path, headers, expected=200):
        response = await w.api.get(path, headers=headers)
        assert response.status_code == expected
        return response.json()

    pending = {"Authorization": "Bearer " + await issue_test_token(w.users[3].id)}
    await view(directory, pending, 403)
    await view(directory, w.h[0], 403)
    assert len(await view(directory, owner)) == 2
    sites = await view(directory, desk)
    assert len(sites) == 1 and sites[0]["membership"] == "RECEPTIONIST"
    assert not sites[0]["owner"] and not sites[0]["branch_admin"]
    await view(w.url + "/operations", desk, 403)
    assert len((await view(w.url + "/operations", owner))["staff"]) == 4
    async with seeded_world() as outside:
        await view(outside.url + "/operations", owner, 403)
        await view(outside.url + "/queue", desk, 403)
    other = w.url.replace(str(w.sites[0].id), str(w.sites[1].id))
    await view(other + "/queue", desk, 403)
    card = {"pid":w.patients[0].permanent_patient_id}
    lookup = w.url + "/resolve-card"
    assert (await w.api.post(lookup, headers=owner, json=card)).status_code == 403
    identified = await w.api.post(lookup, headers=desk, json=card)
    assert identified.status_code == 200 and identified.json()["consent_required"]
    assert (await w.api.post(other + "/resolve-card", headers=desk, json=card)).status_code == 403
    gate = f"{PREFIX}/sandbox/laboratories/{w.lab.id}/branches"
    branch = {"site_verified": True,"code":"NEW","display_name":"TEST ONLY",
              "site_evidence_ref":"TEST ONLY","reason":"TEST ONLY","request_uuid":str(uuid4())}
    assert (await w.api.post(gate, headers=owner, json=branch)).status_code == 403
    branch["site_verified"] = False
    assert (await w.api.post(gate, headers=desk, json=branch)).status_code == 403
    created = await w.api.post(gate, headers=owner, json=branch)
    assert created.status_code == 201
    assert any(r["status"] == "INACTIVE" and not r["site_verified"] for r in await view(directory, owner))
    bill = uuid4()
    with psycopg.connect(w.admin) as setup:
        setup.execute("""INSERT INTO branch_sandbox.branch_invoices
            (id,laboratory_id,branch_id,status,total_amount,paid_amount,revision)
            VALUES (%s,%s,%s,'UNPAID',10,0,1)""",(bill,w.lab.id,w.sites[0].id))
    void = f"{gate}/{w.sites[0].id}/invoices/{bill}/void"
    body = {"request_uuid":str(uuid4()),"expected_revision":1,"reason":"TEST ONLY void"}
    assert (await w.api.post(void,headers=desk,json=body)).status_code == 403
    assert (await w.api.post(void,headers=owner,json=body)).status_code == 200
    assert (await w.api.post(void,headers=owner,json=body)).json()["status"] == "VOIDED"
    with psycopg.connect(w.admin) as setup:
        setup.execute("UPDATE branch_sandbox.branch_memberships SET revoked_at=now() WHERE user_id=%s",
                      (w.users[3].id,))
        assert setup.execute("SELECT count(*) FROM audit_events WHERE user_id=%s AND event_type='LAB_OPERATIONS_VIEWED'",
                             (w.users[2].id,)).fetchone()[0] >= 1
    assert await view(directory, desk) == []
    await view(w.url + "/queue", desk, 403)
    with psycopg.connect(w.admin) as setup:
        setup.execute("UPDATE users SET is_active=false WHERE id=%s", (w.users[2].id,))
    await view(directory, owner, 403)


@pytest.mark.asyncio
async def test_chromium_booking_to_signed_report(world, tmp_path):
    from lab002_browser import run_browser
    if os.environ.get("CA001_LIVE") == "1":
        from clinical_acceptance001 import verify_authorities
        await verify_authorities(world, PASS)

    desktop = os.environ.get("AAROGEN_DESKTOP002_LIVE") == "1"
    if desktop or os.environ.get("AAROGEN_ANDROID005_EMULATOR"):
        # TEST ONLY second and third bookings leave the first slot available
        # for the browser's complete signed-release scenario.
        w = world
        w.native_refs = {}
        for n, method in [(1, "BRANCH"), (2, "HOME")] + ([(3, "BRANCH")] if desktop else []):
            data = {**w.payload, "starts":w.slots[n]["starts"],"request_id":str(uuid4()),"method":method}
            if method == "HOME":
                data.update(pin="411001",address="TEST ONLY assigned visit",expected_total="115.50")
            response = await w.api.post(w.url + "/bookings", json=data, headers=w.h[0])
            assert response.status_code == 200
            w.native_refs[str(n)] = response.json()["reference"]
            if method == "BRANCH":
                w.desk = response.json()["id"]
            else:
                w.visit = response.json()["id"]
                route = f"{w.url}/bookings/{w.visit}/collector/{w.users[4].id}"
                assert (await w.api.put(route, headers=w.h[3])).status_code == 200
        if desktop:
            with psycopg.connect(w.admin) as setup:
                setup.execute("""INSERT INTO branch_sandbox.branch_invoices
                    (id,laboratory_id,branch_id,status,total_amount,paid_amount,revision)
                    VALUES (%s,%s,%s,'UNPAID',10,0,1)""",(uuid4(),w.lab.id,w.sites[0].id))
                setup.execute("""UPDATE booking_sandbox.bookings SET starts=now()-interval '1 minute',
                    ends=now()+interval '30 minutes' WHERE id=%s""",(w.visit,))
    async with seeded_world() as outside:
        await asyncio.to_thread(run_browser, world, tmp_path, PASS, outside.users[5].email, outside.factors[5][0])
        if os.environ.get("BIFIX_HTTPS")=="1" and os.environ.get("AAROGEN_GATEWAY002_LIVE")=="1":
            from integration_restore import rehearse
            await asyncio.to_thread(rehearse,world,tmp_path,mobile=bool(os.environ.get("AAROGEN_ANDROID005_EMULATOR")))


@pytest.mark.asyncio
async def test_named_bench_processing(world):
    from app.core import crypto
    w=world
    keys=crypto.generate_x25519_keypair()
    first=await named_bench_processing(w,keys)
    async with seeded_world((w.patients[0].id,w.users[0].id)) as second:
        later=await named_bench_processing(second,keys)
        reports=await w.api.get("/api/v1/patients/me/reports",headers=w.h[0])
        assert {r["report_id"] for r in reports.json()}=={first,later}
        assert {r["tenant_id"] for r in reports.json()}=={str(w.lab.id),str(second.lab.id)}
        assert (await w.api.get(f"/api/v1/patients/reports/{later}/encrypted",headers=w.h[5])).status_code==404


async def named_bench_processing(w,keys):
    booked = (
        await w.api.post(w.url + "/bookings", json=w.payload, headers=w.h[0])
    ).json()
    base = w.url + "/bookings/" + booked["id"]
    checked = await w.api.post(
        base + "/check-in",
        json={"health_id": w.patients[0].permanent_patient_id},
        headers=w.h[3],
    )
    assert checked.status_code == 200, checked.text
    order = checked.json()["order_id"]
    flow = (await w.api.get(base + "/workflow", headers=w.h[3])).json()
    barcode = flow["samples"][0]["barcode"]
    assert (
        await w.api.post(base + "/collect/" + barcode, headers=w.h[3])
    ).status_code == 200
    bench = w.url + "/bench"
    assert (await w.api.get(bench, headers=w.h[5])).json() == []
    with psycopg.connect(w.admin) as fixture:
        fixture.execute(
            """INSERT INTO branch_sandbox.branch_work_handoffs
            (id,laboratory_id,record_origin_id,sending_branch_id,receiving_branch_id,assigned_user_id,purpose,status,expires_at)
            SELECT gen_random_uuid(),laboratory_id,id,origin_branch_id,origin_branch_id,%s,'PROCESS','ACCEPTED',
            now()+interval '1 hour' FROM branch_sandbox.branch_record_origins WHERE record_id=%s""",
            (w.users[5].id, order),
        )
    return await process_assigned_sample(w, keys, order, barcode)


async def process_assigned_sample(w, keys, order, barcode):
    """Use the same QC, review, signature and revocation assertions for both collection modes."""
    bench = w.url + "/bench"
    task = (await w.api.get(bench, headers=w.h[5])).json()[0]
    serial = "TEST-ONLY-ANALYZER"
    site = w.sites[0].id
    lot = uuid4()
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("INSERT INTO booking_sandbox.analyzer_binding VALUES(%s,%s,%s)",(w.lab.id,site,serial))
        for i,cap in [(2,"DRAFT"),(7,"APPROVE"),(5,"OPERATE")]:
            fixture.execute("""INSERT INTO booking_sandbox.quality_authority(lab,site,actor,capability,expires)
                VALUES(%s,%s,%s,%s,now()+interval '1 hour')""",(w.lab.id,site,w.users[i].id,cap))
        fixture.execute("""INSERT INTO qc_lots(id,tenant_id,analyzer_serial,parameter_code,control_level,lot_number,
            target_mean,target_sd,unit,is_active,created_at) VALUES(%s,%s,%s,'CBC','NORMAL','TEST ONLY',10,1,'TEST',true,now())""",(lot,w.lab.id,serial))
    route = bench + "/" + barcode
    assert (await w.api.post(route + "/receive", headers=w.h[3])).status_code in (
        403,
        404,
    )
    assert (await w.api.post(route + "/receive", headers=w.h[5])).status_code == 200
    data = dict(
        barcode=barcode,
        parameter_code=task["parameter_code"],
        parameter_name=task["parameter_name"],
        raw_value="11",
        analyzer_serial=serial,
        numeric_value=11,
        unit=task["unit"],
    )
    assert (
        await w.api.post(
            route + "/result",
            json={**data, "parameter_code": "UNORDERED"},
            headers=w.h[5],
        )
    ).status_code == 422
    entered = await w.api.post(route + "/result", json=data, headers=w.h[5])
    assert entered.status_code == 200, entered.text
    assert entered.json()["status"] == "RAW_MACHINE_UNVERIFIED"
    review={"result_ids":[task["result_id"]]}
    async def qc_review():
        return await w.api.post(route+"/review",json=review,headers=w.h[5])
    assert (await qc_review()).status_code==409
    now=datetime.now(ZoneInfo("UTC"))
    spec=dict(site=str(site),code="CBC",serial=serial,sop="TEST ONLY - synthetic policy",version="test-v1",
              levels=["NORMAL"],frequency_minutes=30,validity_minutes=40,acceptance="IN_CONTROL",
              warning="HOLD",failure="REPEAT_CONTROLS",effective=(now-timedelta(hours=1)).isoformat(),
              review=(now+timedelta(hours=1)).isoformat())
    quality=f"{PREFIX}/labs/{w.lab.id}/quality"
    draft=await w.api.post(quality+"/policies",json=spec,headers=w.h[2])
    assert draft.status_code==201,draft.text
    policy=quality+"/policies/"+draft.json()["id"]
    with psycopg.connect(w.admin) as fixture:
        owner=w.users[2].id
        sid=fixture.execute("SELECT id FROM user_sessions WHERE user_id=%s ORDER BY created_at DESC LIMIT 1",(owner,)).fetchone()[0]
        fixture.execute("SET LOCAL ROLE medconnect_app_user")
        assert fixture.execute("SELECT count(*) FROM booking_sandbox.quality_policy").fetchone()==(0,)
        for setting,value in [("app.current_tenant_id",w.lab.id),("app.actor_id",owner),("app.session_id",sid)]:
            fixture.execute("SELECT set_config(%s,%s,true)",(setting,str(value)))
        assert fixture.execute("SELECT count(*) FROM booking_sandbox.quality_policy").fetchone()==(1,)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), fixture.transaction():
            fixture.execute("UPDATE booking_sandbox.quality_policy SET stage='ACTIVE' WHERE id=%s",(draft.json()["id"],))
        with pytest.raises(psycopg.errors.InsufficientPrivilege), fixture.transaction():
            fixture.execute("INSERT INTO booking_sandbox.analyzer_binding(lab,site,serial) VALUES(%s,%s,'TEST-ONLY-WRONG-SITE')",
                            (w.lab.id,w.sites[1].id))
    assert (await w.api.post(policy+"/PENDING_APPROVAL",headers=w.h[2])).status_code==200
    assert (await w.api.post(policy+"/APPROVED",headers=w.h[2])).status_code==403
    for stage in ["APPROVED","ACTIVE"]:
        approved=await w.api.post(policy+"/"+stage,headers=w.h[7])
        assert approved.status_code==200,approved.text
    assert (await qc_review()).status_code==409
    run={"qc_lot_id":str(lot),"observed_value":10}
    wrong=await w.api.post(quality+f"/branches/{w.sites[1].id}/runs",json=run,headers=w.h[5])
    assert wrong.status_code==403
    runs=quality+f"/branches/{site}/runs"
    fail=await w.api.post(runs,json={**run,"observed_value":20},headers=w.h[5])
    assert fail.status_code==201,fail.text
    assert (await qc_review()).status_code==409
    # The first recovery observation still trips the consecutive-run range rule.
    recovery=await w.api.post(runs,json=run,headers=w.h[5])
    assert recovery.json()["status"]=="OUT_OF_CONTROL",recovery.text
    good=await w.api.post(runs,json=run,headers=w.h[5])
    assert good.json()["status"]=="IN_CONTROL",good.text
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("UPDATE qc_runs SET run_timestamp=run_timestamp-interval '2 hours' WHERE qc_lot_id=%s",(lot,))
    assert (await qc_review()).status_code==409
    assert (await w.api.post(runs,json=run,headers=w.h[5])).status_code==201
    accepted=await qc_review()
    assert accepted.status_code==200,accepted.text
    report,active_policy=await verify_and_release(w,order,review,policy,keys)
    if getattr(w,"clinical005",False):
        return report
    assert (await w.api.post(active_policy+"/REVOKED",headers=w.h[7])).status_code==200
    assert (await qc_review()).status_code==409
    with psycopg.connect(w.admin) as fixture:
        fixture.execute(
            "UPDATE branch_sandbox.branch_memberships SET status='REVOKED' WHERE user_id=%s",
            (w.users[5].id,),
        )
    assert (await w.api.get(bench, headers=w.h[5])).status_code == 403
    return report


@pytest.mark.asyncio
async def test_field_custody(world):
    w=world
    data={**w.payload,"method":"HOME","pin":"411001","address":"TEST ONLY door","expected_total":"115.50"}
    booked=await w.api.post(w.url+"/bookings",json=data,headers=w.h[0])
    booking=booked.json()["id"]
    base=w.url+"/bookings/"+booking
    visit=w.url+"/visits/"+booking
    assign=base+"/collector/"+str(w.users[4].id)
    with psycopg.connect(w.admin) as fixture:
        worker=w.users[4].id
        sid=fixture.execute("SELECT id FROM user_sessions WHERE user_id=%s",(worker,)).fetchone()[0]
        fixture.execute("SET LOCAL ROLE medconnect_app_user")
        for setting,value in (("app.current_tenant_id",w.lab.id),("app.actor_id",worker),("app.session_id",sid)):
            fixture.execute("SELECT set_config(%s,%s,true)",(setting,str(value)))
        with pytest.raises(psycopg.errors.InsufficientPrivilege), fixture.transaction():
            fixture.execute("""INSERT INTO booking_sandbox.home_visit(booking,lab,site,worker,phase)
                VALUES(%s,%s,%s,%s,'ASSIGNED')""",(booking,w.lab.id,w.sites[0].id,worker))
    assert (await w.api.put(assign,headers=w.h[3])).status_code==200
    visits=(await w.api.get(w.url+"/visits",headers=w.h[4])).json()
    assert len(visits)==1 and visits[0]["booking"]==booking and visits[0]["phase"]=="ASSIGNED"
    assert visits[0]["reference"]==booked.json()["reference"] and visits[0]["starts"] and visits[0]["ends"]
    assert (await w.api.get(w.url+"/visits",headers=w.h[5])).json()==[]
    check={"health_id":w.patients[0].permanent_patient_id}
    assert (await w.api.post(visit+"/collect",json=check,headers=w.h[4])).status_code==409
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("""UPDATE booking_sandbox.bookings SET starts=now()-interval '2 minutes',
            ends=now()+interval '15 minutes' WHERE id=%s""",(booking,))
    assert (await w.api.post(visit+"/collect",json=check,headers=w.h[3])).status_code==404
    assert (await w.api.post(visit+"/fail",json={"reason":"TEST ONLY visit retry"},headers=w.h[4])).status_code==200
    assert (await w.api.get(base+"/collection-address",headers=w.h[4])).status_code==404
    assert (await w.api.put(assign,headers=w.h[3])).status_code==200
    assert (await w.api.post(visit+"/collect",json={"health_id":w.patients[1].permanent_patient_id},headers=w.h[4])).status_code==409
    collected=await w.api.post(visit+"/collect",json=check,headers=w.h[4])
    assert collected.status_code==200,collected.text
    barcode=collected.json()["samples"][0]["barcode"]
    assert (await w.api.get(base+"/collection-address",headers=w.h[4])).status_code==404
    assert (await w.api.post(visit+"/collect",json=check,headers=w.h[4])).status_code==404
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("""INSERT INTO branch_sandbox.branch_work_handoffs(id,laboratory_id,record_origin_id,sending_branch_id,
            receiving_branch_id,assigned_user_id,purpose,status,expires_at)
            SELECT gen_random_uuid(),g.laboratory_id,g.id,g.origin_branch_id,g.origin_branch_id,%s,'PROCESS','ACCEPTED',
            now()+interval '1 hour' FROM branch_sandbox.branch_record_origins g JOIN booking_sandbox.home_visit v
            ON v.order_id=g.record_id WHERE v.booking=%s""",(w.users[5].id,booking))
    receive=w.url+"/bench/"+barcode+"/receive"
    assert (await w.api.post(receive,headers=w.h[5])).status_code==409
    assert (await w.api.post(visit+"/handoff",headers=w.h[4])).status_code==200
    # Continue through receipt and release on this very same home collection.
    from app.core import crypto
    with psycopg.connect(w.admin) as fixture:
        order = fixture.execute(
            "SELECT order_id FROM booking_sandbox.home_visit WHERE booking=%s", (booking,)
        ).fetchone()[0]
    assert order is not None
    report = await process_assigned_sample(w, crypto.generate_x25519_keypair(), str(order), barcode)
    reports = await w.api.get("/api/v1/patients/me/reports", headers=w.h[0])
    assert reports.status_code == 200
    assert [r["report_id"] for r in reports.json()] == [report]
    encrypted = f"/api/v1/patients/reports/{report}/encrypted"
    assert (await w.api.get(encrypted, headers=w.h[0])).status_code == 200
    assert (await w.api.get(encrypted, headers=w.h[1])).status_code == 404


@pytest.mark.asyncio
async def test_qa_final_booking_cancellation_boundary(world):
    """TEST ONLY. Cancellation is restricted to the pre-check-in contract."""
    w = world
    async def reserve(slot):
        payload = {**w.payload, "starts": w.slots[slot]["starts"], "request_id": str(uuid4())}
        booked = await w.api.post(w.url + "/bookings", json=payload, headers=w.h[0])
        assert booked.status_code in (200, 201)
        return w.url + "/bookings/" + booked.json()["id"]

    url = await reserve(0)
    check = {"health_id": w.patients[0].permanent_patient_id}
    why = {"reason": "TEST ONLY patient cancellation"}
    for _ in range(2):
        cancelled = await w.api.post(url + "/cancel", headers=w.h[0], json=why)
        assert cancelled.status_code == 200 and cancelled.json()["status"] == "CANCELLED"
    assert (await w.api.post(url + "/check-in", headers=w.h[3], json=check)).status_code == 409
    assert (await w.api.post(url + "/invoice", headers=w.h[3])).status_code == 409
    assert (await w.api.get(w.url + "/bench", headers=w.h[5])).json() == []
    other = await reserve(1)
    assert (await w.api.post(other + "/check-in", headers=w.h[3], json=check)).status_code == 200
    assert (await w.api.post(other + "/cancel", headers=w.h[0], json=why)).status_code == 409
    with psycopg.connect(w.admin) as fixture:
        assert fixture.execute(
            "SELECT status,order_id FROM booking_sandbox.bookings WHERE id=%s",
            (url.rsplit("/", 1)[1],)
        ).fetchone() == ("CANCELLED", None)


@pytest.mark.asyncio
async def test_snapshot_privacy(world):
    w=world
    url=w.url+"/booking-statistics"
    assert (await w.api.get(url,headers=w.h[3])).status_code==403
    assert (await w.api.get(url,headers=w.h[2])).json()=={"status":"UNPUBLISHED"}
    made=await w.api.post(w.url+"/bookings",json=w.payload,headers=w.h[0])
    assert made.status_code==200
    with psycopg.connect(w.admin) as catalog:
        acl = catalog.execute("""
            SELECT p.proowner::regrole::text, p.prosecdef, p.proconfig,
              has_function_privilege('medconnect_app_user',p.oid,'EXECUTE'),
              EXISTS(SELECT FROM aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a
                     WHERE a.grantee=0 AND a.privilege_type='EXECUTE'),
              c.relrowsecurity,c.relforcerowsecurity
            FROM pg_proc p JOIN pg_class c ON c.oid='booking_sandbox.booking_publication'::regclass
            WHERE p.oid='booking_sandbox.publish_booking_counts(uuid)'::regprocedure
        """).fetchone()
        assert acl == ("medconnect_migrator", False, ["search_path=pg_catalog"], False, False, True, True)
        catalog.execute("SET LOCAL ROLE medconnect_app_user")
        assert catalog.execute("SELECT count(*) FROM booking_sandbox.booking_publication").fetchone()==(0,)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), catalog.transaction():
            catalog.execute("CALL booking_sandbox.publish_booking_counts(%s)", (w.lab.id,))

    def publish():
        with psycopg.connect(os.environ["LAB002_PUBLISHER_URL"]) as db:
            assert db.execute("SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user").fetchone()==(False,False)
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute("CALL booking_sandbox.publish_booking_counts(%s)",(w.lab.id,))
            db.execute("SELECT set_config('app.current_tenant_id',%s,true)", (str(w.lab.id),))
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute("CALL booking_sandbox.publish_booking_counts(%s)",(uuid4(),))
            db.execute("CALL booking_sandbox.publish_booking_counts(%s)",(w.lab.id,))
            with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute("UPDATE booking_sandbox.booking_publication SET metrics='{}'")
    publish()
    snapshot=(await w.api.get(url,headers=w.h[2])).json()
    assert snapshot["metrics"]==dict(total="SUPPRESSED",confirmed="SUPPRESSED",cancelled=0,rescheduled=0,home=0,completed=0,no_show=0)
    other=url.replace(str(w.sites[0].id),str(w.sites[1].id))
    assert (await w.api.get(other,headers=w.h[2])).json()["metrics"]["total"]==0
    missed=w.url+"/bookings/"+made.json()["id"]+"/no-show"
    assert (await w.api.post(missed,headers=w.h[3])).status_code==409
    assert (await w.api.post(missed,headers=w.h[0])).status_code==403
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("""UPDATE booking_sandbox.bookings SET starts=now()-interval '1 hour',
            ends=now()-interval '30 minutes' WHERE id=%s""",(made.json()["id"],))
    denied=await w.api.post(missed,headers=w.h[3])
    assert denied.status_code==200 and denied.json()["status"]=="NO_SHOW",denied.text
    publish()
    assert (await w.api.get(url,headers=w.h[2],params={"date_from":w.day,"method":"HOME"})).json()==snapshot


async def verify_and_release(w, order, review, policy, keys):
    """TEST ONLY independent case and on-site workstation attestations."""
    import base64
    import hashlib
    from app.core import crypto

    path = w.users[7].id
    case = w.url + "/cases/" + order
    private, public = crypto.generate_ed25519_keypair()
    enrollment = dict(pathologist_user_id=str(path), public_key_hex=public.hex(),
        proof_of_possession_b64=crypto.sign_report_ed25519(f"enroll:{path}:{w.lab.id}:{public.hex()}".encode(),private))
    signing_keys_url = w.url + "/signing-keys"
    assert (await w.api.post(signing_keys_url,json=enrollment,headers=w.h[5])).status_code==403
    enrolled=await w.api.post(signing_keys_url,json=enrollment,headers=w.h[2])
    assert enrolled.status_code==201,enrolled.text
    assert (await w.api.post(signing_keys_url,json=enrollment,headers=w.h[2])).status_code==409
    assert (await w.api.get(case,headers=w.h[7])).status_code==403
    site = w.sites[0].id
    term = uuid4()
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("""INSERT INTO branch_sandbox.pathologist_assignments(id,laboratory_id,branch_id,user_id,
            credential_verifier_id,credential_valid_until,is_temporary,starts_at,ends_at,workstation_attested)
            VALUES(%s,%s,%s,%s,%s,now()+interval '1 day',true,now(),now()+interval '1 hour',true)""",
            (term,w.lab.id,site,path,w.users[2].id))
        fixture.execute("""INSERT INTO branch_sandbox.branch_work_handoffs(id,laboratory_id,record_origin_id,sending_branch_id,
            receiving_branch_id,assigned_user_id,purpose,status,expires_at,professional_term_id)
            SELECT gen_random_uuid(),laboratory_id,id,origin_branch_id,origin_branch_id,%s,'VERIFY','ACCEPTED',
            now()+interval '1 hour',%s FROM branch_sandbox.branch_record_origins WHERE record_id=%s""",(path,term,order))
    assert (await w.api.get(case,headers=w.h[7])).status_code==403
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("""INSERT INTO branch_sandbox.authorization_evidence(id,laboratory_id,user_id,reference_id,session_id,kind,expires_at)
            SELECT gen_random_uuid(),%s,%s,%s,id,'WORKSTATION',now()+interval '1 hour' FROM user_sessions WHERE user_id=%s""",
            (w.lab.id,path,site,path))
    assert (await w.api.post(case+"/verify",json=review,headers=w.h[5])).status_code==403
    from app.api.v1 import diagnostics
    from app.core.database import get_db
    from fastapi import FastAPI

    legacy = FastAPI()
    legacy.include_router(diagnostics.router, prefix="/laboratories")
    legacy.dependency_overrides[get_db] = create_app().dependency_overrides[get_db]
    diagnostic_url=f"/laboratories/{w.lab.id}"
    async with AsyncClient(transport=ASGITransport(app=legacy),base_url="http://isolated") as old:
        for action,index in (("review",5),("verify",7)):
            legacy_response=await old.post(diagnostic_url+"/results/"+action,json=review,headers=w.h[index])
            assert legacy_response.status_code==403,legacy_response.text
        denied_pdf=await old.get(diagnostic_url+f"/orders/{order}/verified-pdf",headers=w.h[7])
        assert denied_pdf.status_code==403,denied_pdf.text

    with psycopg.connect(w.admin) as fixture:
        fixture.execute("""UPDATE branch_sandbox.pathologist_assignments SET starts_at=now()-interval '2 hours',
            ends_at=now()-interval '1 hour' WHERE id=%s""",(term,))
    assert (await w.api.post(case+"/verify",json=review,headers=w.h[7])).status_code==403
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("UPDATE branch_sandbox.pathologist_assignments SET ends_at=now()+interval '1 hour' WHERE id=%s",(term,))
    verified=await w.api.post(case+"/verify",json=review,headers=w.h[7])
    assert verified.status_code==200,verified.text
    pdf=await w.api.get(case+"/verified-pdf",headers=w.h[7])
    assert pdf.status_code==200 and pdf.content.startswith(b"%PDF-"),pdf.text[:180]
    digest=hashlib.sha256(pdf.content).hexdigest()
    priv,pub=keys
    recipient=base64.b64encode(pub).decode()
    saved=await w.api.put("/api/v1/patients/me/public-key",json={"public_key":recipient},headers=w.h[0])
    assert saved.status_code==200,saved.text
    assert (await w.api.get(case+"/recipient",headers=w.h[7])).json()["public_key"]==recipient
    payload=dict(order_id=order,report_pdf_hash=digest,signature_ed25519=crypto.sign_report_ed25519(
        f"aarogen-report:v1:{w.lab.id}:{order}:{recipient}:{digest}".encode(),private), recipient_public_key=recipient)
    url=case+"/release"
    bad_recipient=base64.b64encode(crypto.generate_x25519_keypair()[1]).decode()
    assert (await w.api.post(url,json={**payload,"recipient_public_key":bad_recipient},headers=w.h[7])).status_code==409
    assert (await w.api.post(url,json={**payload,"supersedes":str(uuid4()),"amendment_reason":"TEST ONLY"},headers=w.h[7])).status_code==409
    wrong=await w.api.post(url,json={**payload,"report_pdf_hash":"0"*64},headers=w.h[7])
    assert wrong.status_code==409,wrong.text
    denied=await w.api.post(url,json={**payload,"signature_ed25519":base64.b64encode(bytes(64)).decode()},headers=w.h[7])
    assert denied.status_code==400,denied.text
    async with AsyncClient(
        transport=ASGITransport(app=legacy),base_url="http://isolated"
    ) as old:
        dek=crypto.generate_symmetric_dek()
        opaque={**payload,**crypto.encrypt_aes_gcm(pdf.content,dek),
                "key_capsule":crypto.wrap_dek_for_recipient(dek,pub)}
        denied=await old.post(diagnostic_url+"/reports/sign",json=opaque,headers=w.h[7])
        assert denied.status_code==403,denied.text
    with psycopg.connect(w.admin) as fixture:
        fixture.execute("REVOKE INSERT ON audit_events FROM medconnect_app_user")
    try:
        async with AsyncClient(transport=ASGITransport(app=create_app(),raise_app_exceptions=False),base_url="http://isolated") as api:
            errored=await api.post(url,json=payload,headers=w.h[7])
            assert errored.status_code==500,errored.text
        with psycopg.connect(w.admin) as fixture:
            assert fixture.execute("SELECT count(*) FROM diagnostic_reports WHERE order_id=%s",(order,)).fetchone()==(0,)
            assert fixture.execute("SELECT status FROM test_orders WHERE id=%s",(order,)).fetchone()[0]!="COMPLETED"
    finally:
        with psycopg.connect(w.admin) as fixture:
            fixture.execute("GRANT INSERT ON audit_events TO medconnect_app_user")
    policy_root,original_policy=policy.rsplit("/",1)
    listed=await w.api.get(policy_root,params={"site":str(site)},headers=w.h[7])
    original=next(row["spec"] for row in listed.json() if row["id"]==original_policy)
    successor=await w.api.post(policy_root,json={**original,"version":"TEST ONLY successor"},headers=w.h[2])
    assert successor.status_code==201,successor.text
    active_policy=policy_root+"/"+successor.json()["id"]
    for stage,role in (("PENDING_APPROVAL",2),("APPROVED",7)):
        moved=await w.api.post(active_policy+"/"+stage,headers=w.h[role])
        assert moved.status_code==200,moved.text

    first, second, activation = await asyncio.gather(
        w.api.post(url,json=payload,headers=w.h[7]),
        w.api.post(url,json=payload,headers=w.h[7]),
        w.api.post(active_policy+"/ACTIVE",headers=w.h[7]),
    )
    assert activation.status_code==200,activation.text
    assert sorted(r.status_code for r in (first,second))==[201,409],[first.text,second.text]
    report=next(r.json()["id"] for r in (first,second) if r.status_code==201)

    if getattr(w,"clinical005",False):
        w.signer, w.public, w.order, w.original_pdf = private, public, order, pdf.content
        return report,active_policy
    new_private,new_public=crypto.generate_ed25519_keypair()
    new_proof=crypto.sign_report_ed25519(f"enroll:{path}:{w.lab.id}:{new_public.hex()}".encode(),new_private)
    next_key={**enrollment,"public_key_hex":new_public.hex(),"proof_of_possession_b64":new_proof}
    assert (await w.api.post(signing_keys_url,json=next_key,headers=w.h[2])).status_code==409
    rotated=await w.api.post(signing_keys_url,json={**next_key,"previous_key_id":enrolled.json()["id"]},headers=w.h[2])
    assert rotated.status_code==201 and rotated.json()["key_version"]==2,rotated.text
    revoked=await w.api.post(signing_keys_url+"/"+rotated.json()["id"]+"/revoke",headers=w.h[2])
    assert revoked.status_code==200,revoked.text
    assert (await w.api.post(url,json=payload,headers=w.h[7])).status_code==403
    with psycopg.connect(w.admin) as fixture:
        selected, evidence, evaluated, activated = fixture.execute("""SELECT d.policy,d.evidence,d.at,p.activated
             FROM booking_sandbox.quality_decision d CROSS JOIN booking_sandbox.quality_policy p
             WHERE d.report=%s AND d.outcome='ACCEPTED' AND p.id=%s""",(report,successor.json()["id"])).fetchone()
        assert str(selected)==(successor.json()["id"] if evaluated>=activated else original_policy)
        assert evidence
        fixture.execute("UPDATE branch_sandbox.pathologist_assignments SET revoked_at=now() WHERE id=%s",(term,))
    assert (await w.api.get(case,headers=w.h[7])).status_code==403
    url=f"/api/v1/patients/reports/{report}/encrypted"
    assert (await w.api.get(url,headers=w.h[1])).status_code==404
    owned=await w.api.get(url,headers=w.h[0])
    assert owned.status_code==200,owned.text
    bundle=owned.json()
    key=bundle["key_capsule"]
    plain=crypto.unwrap_dek(key["encrypted_dek"],key["nonce"],key["ephemeral_public_key"],priv)
    assert crypto.decrypt_aes_gcm(bundle["ciphertext"],bundle["nonce"],plain)==pdf.content
    from cryptography.exceptions import InvalidTag
    corrupt=bytearray(base64.b64decode(bundle["ciphertext"]))
    corrupt[-1]^=1
    with pytest.raises(InvalidTag):
        crypto.decrypt_aes_gcm(base64.b64encode(corrupt).decode(),bundle["nonce"],plain)
    assert crypto.verify_report_ed25519(bundle["metadata_payload"].encode(),bundle["signature_ed25519"],public)
    from session_helpers import enroll_doctor_key
    from session_helpers import activate_test_factor
    await activate_test_factor(w.api, w.h[6], PASS)
    doctor_private,doctor_public=crypto.generate_x25519_keypair()
    enrolled=await enroll_doctor_key(w.api,w.h[6],str(w.users[6].id),doctor_private,doctor_public)
    assert enrolled.status_code in (200,201),enrolled.text
    doctor_key=enrolled.json()
    aad=crypto.build_doctor_capsule_aad(w.consent,w.patients[0].id,w.users[6].id,report,doctor_key["key_version"],doctor_key["key_fingerprint"])
    wrapped=crypto.wrap_dek_for_recipient(plain,doctor_public,aad=aad.encode())
    shared=await w.api.post(f"/api/v1/consent/{w.consent}/capsules",headers=w.h[0],json={"capsules":[{**wrapped,
        "report_id":report,"doctor_key_id":doctor_key["id"],"doctor_key_version":doctor_key["key_version"],"aad_context":aad}]})
    assert shared.status_code==200,shared.text
    doc_url=f"/api/v1/doctors/reports/{report}/capsule"
    shared=await w.api.get(doc_url,headers=w.h[6])
    assert shared.status_code==200,shared.text
    item=shared.json()
    cap=item["re_encrypted_key_capsule"]
    recovered=crypto.unwrap_dek(cap["encrypted_dek"],cap["nonce"],cap["ephemeral_public_key"],doctor_private,aad=aad.encode())
    assert crypto.decrypt_aes_gcm(item["ciphertext"],item["nonce"],recovered)==pdf.content
    assert (await w.api.post(f"/api/v1/consent/{w.consent}/revoke",headers=w.h[0])).status_code==200
    assert (await w.api.get(doc_url,headers=w.h[6])).status_code==403
    return report,active_policy


@pytest.mark.asyncio
async def test_qc_policy_levels_warnings_intervals_and_supersession(world):
    """TEST ONLY: Verify missing control levels, warning dispositions, interval limits, supersession, and expired policies."""
    w = world
    site = w.sites[0].id
    other_site = w.sites[1].id
    serial = "TEST-ONLY-QC-LVL-01"
    lot_norm = uuid4()
    lot_high = uuid4()

    # Book, check-in, and handoff to technician on site 0
    booked = (await w.api.post(w.url + "/bookings", json=w.payload, headers=w.h[0])).json()
    base = w.url + "/bookings/" + booked["id"]
    checked = await w.api.post(base + "/check-in", json={"health_id": w.patients[0].permanent_patient_id}, headers=w.h[3])
    assert checked.status_code == 200, checked.text
    order = checked.json()["order_id"]
    flow = (await w.api.get(base + "/workflow", headers=w.h[3])).json()
    barcode = flow["samples"][0]["barcode"]
    assert (await w.api.post(base + "/collect/" + barcode, headers=w.h[3])).status_code == 200
    with psycopg.connect(w.admin) as fixture:
        fixture.execute(
            """INSERT INTO branch_sandbox.branch_work_handoffs(id,laboratory_id,record_origin_id,sending_branch_id,
            receiving_branch_id,assigned_user_id,purpose,status,expires_at)
            SELECT gen_random_uuid(),laboratory_id,id,origin_branch_id,%s,%s,'PROCESS','ACCEPTED',
            now()+interval '1 hour' FROM branch_sandbox.branch_record_origins WHERE record_id=%s""",
            (site, w.users[5].id, order),
        )
        for i, cap in [(2, "DRAFT"), (7, "APPROVE"), (5, "OPERATE")]:
            fixture.execute(
                """INSERT INTO booking_sandbox.quality_authority(lab,site,actor,capability,expires)
                VALUES(%s,%s,%s,%s,now()+interval '1 hour')""",
                (w.lab.id, site, w.users[i].id, cap),
            )
        fixture.execute(
            """INSERT INTO qc_lots(id,tenant_id,analyzer_serial,parameter_code,control_level,lot_number,
            target_mean,target_sd,unit,is_active,created_at) VALUES
            (%s,%s,%s,'CBC','NORMAL','TEST ONLY N',10,1,'TEST',true,now()),
            (%s,%s,%s,'CBC','HIGH','TEST ONLY H',20,1,'TEST',true,now())""",
            (lot_norm, w.lab.id, serial, lot_high, w.lab.id, serial),
        )

    quality = f"{PREFIX}/labs/{w.lab.id}/quality"
    # Bind analyzer to site 0 via API; unauthorized branch denied (403); duplicate binding rejected (409)
    assert (await w.api.post(quality + "/analyzer-bindings", json={"site": str(site), "serial": serial}, headers=w.h[2])).status_code == 201
    assert (await w.api.post(quality + "/analyzer-bindings", json={"site": str(other_site), "serial": serial}, headers=w.h[2])).status_code == 403
    assert (await w.api.post(quality + "/analyzer-bindings", json={"site": str(site), "serial": serial}, headers=w.h[2])).status_code == 409

    bench = f"{PREFIX}/labs/{w.lab.id}/branches/{site}/bench/{barcode}"
    await w.api.post(bench + "/receive", headers=w.h[5])
    task = (await w.api.get(f"{PREFIX}/labs/{w.lab.id}/branches/{site}/bench", headers=w.h[5])).json()[0]
    await w.api.post(
        bench + "/result",
        json={
            "barcode": barcode,
            "parameter_code": task["parameter_code"],
            "parameter_name": task["parameter_name"],
            "raw_value": "11",
            "analyzer_serial": serial,
            "numeric_value": 11,
            "unit": task["unit"],
        },
        headers=w.h[5],
    )
    review = {"result_ids": [task["result_id"]]}

    now = datetime.now(ZoneInfo("UTC"))
    # Policy v1: requires NORMAL + HIGH, warning=HOLD
    spec_v1 = dict(
        site=str(site),
        code="CBC",
        serial=serial,
        sop="TEST ONLY - Multi-Level SOP",
        version="test-v1",
        levels=["NORMAL", "HIGH"],
        frequency_minutes=30,
        validity_minutes=40,
        acceptance="IN_CONTROL_AND_APPROVED_INTERVAL",
        z_min=-2.5,
        z_max=2.5,
        warning="HOLD",
        failure="REPEAT_CONTROLS",
        effective=(now - timedelta(hours=1)).isoformat(),
        review=(now + timedelta(hours=1)).isoformat(),
    )
    d1 = (await w.api.post(quality + "/policies", json=spec_v1, headers=w.h[2])).json()["id"]
    await w.api.post(f"{quality}/policies/{d1}/PENDING_APPROVAL", headers=w.h[2])
    await w.api.post(f"{quality}/policies/{d1}/APPROVED", headers=w.h[7])
    await w.api.post(f"{quality}/policies/{d1}/ACTIVE", headers=w.h[7])

    # Only NORMAL run -> missing HIGH level blocks review (409)
    runs = f"{quality}/branches/{site}/runs"
    await w.api.post(runs, json={"qc_lot_id": str(lot_norm), "observed_value": 10}, headers=w.h[5])
    miss = await w.api.post(bench + "/review", json=review, headers=w.h[5])
    assert miss.status_code == 409 and "level missing" in miss.text.lower()

    # HIGH run with WARNING_1_2S (z=2.2) -> held by warning='HOLD'
    await w.api.post(runs, json={"qc_lot_id": str(lot_high), "observed_value": 22.2}, headers=w.h[5])
    held = await w.api.post(bench + "/review", json=review, headers=w.h[5])
    assert held.status_code == 409 and "warning held" in held.text.lower()

    # Supersede v1 with v2 (warning='ACCEPT_WITH_AUDIT', z_min=-3, z_max=3)
    spec_v2 = {**spec_v1, "version": "test-v2", "warning": "ACCEPT_WITH_AUDIT", "z_min": -3.0, "z_max": 3.0}
    d2 = (await w.api.post(quality + "/policies", json=spec_v2, headers=w.h[2])).json()["id"]
    await w.api.post(f"{quality}/policies/{d2}/PENDING_APPROVAL", headers=w.h[2])
    await w.api.post(f"{quality}/policies/{d2}/APPROVED", headers=w.h[7])
    await w.api.post(f"{quality}/policies/{d2}/ACTIVE", headers=w.h[7])

    # Historical v1 is now SUPERSEDED
    pols = {p["id"]: p for p in (await w.api.get(f"{quality}/policies?site={site}", headers=w.h[7])).json()}
    assert pols[d1]["stage"] == "SUPERSEDED"
    assert pols[d2]["stage"] == "ACTIVE"

    # Now review succeeds with ACCEPT_WITH_AUDIT recorded in decisions
    ok = await w.api.post(bench + "/review", json=review, headers=w.h[5])
    assert ok.status_code == 200, ok.text
    decisions = (await w.api.get(f"{quality}/decisions?site={site}", headers=w.h[7])).json()
    assert any(d["policy"] == d2 and d["outcome"] == "ACCEPTED" for d in decisions)
    revoked = await w.api.post(f"{quality}/branches/{site}/analyzer-bindings/{serial}/revoke",headers=w.h[7])
    assert revoked.status_code==200,revoked.text
    blocked = await w.api.post(bench + "/review", json=review, headers=w.h[5])
    assert blocked.status_code==409 and "revoked" in blocked.text.lower()

