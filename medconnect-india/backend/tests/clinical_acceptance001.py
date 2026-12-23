"""TEST ONLY governance checks against the disposable LAB-002 fixture."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import psycopg
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.api.v1 import admin
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.user import User
from session_helpers import activate_test_factor, issue_test_token


async def verify_authorities(w, password):
    assert settings.ENVIRONMENT == "testing"
    async with AsyncSessionLocal() as db, db.begin():
        reviewer = User(full_name="TEST ONLY independent reviewer", is_platform_admin=True,
                        email=f"{uuid4().hex}@example.com", password_hash=hash_password(password))
        db.add(reviewer)
        await db.flush()
        uid = reviewer.id
        for cap in ("LAB_VERIFICATION", "BRANCH_VERIFICATION", "DOCTOR_VERIFICATION"):
            await db.execute(text("""INSERT INTO admin_role_grants (user_id, capability, granted_by, reason)
                VALUES (:u,:cap,:g,'TEST ONLY governance')"""), dict(u=uid,cap=cap,g=w.users[3].id))
    headers = {"Authorization":"Bearer "+await issue_test_token(str(uid))}
    await activate_test_factor(w.api, headers, password)
    app = FastAPI()
    app.include_router(admin.router, prefix="/api/v1/admin")
    lab, site, doc = w.lab.id, w.sites[0].id, w.users[6].id
    # Clear fixture flags. Approve through the restricted application role.
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE users SET is_doctor_verified=false WHERE id=%s",(doc,))
        db.execute("UPDATE laboratories SET is_active=false WHERE id=%s",(lab,))
        db.execute("UPDATE branch_sandbox.laboratory_branches SET site_verified=false WHERE id=%s",(site,))
        assert not db.execute("SELECT booking_sandbox.eligible(%s,%s)",(lab,site)).fetchone()[0]
    ref = "TEST ONLY no credential"
    async with AsyncClient(transport=ASGITransport(app=app),base_url="http://testserver") as api:
        for kind, actor, data in (
            ("doctors",6,dict(doctor_user_id=str(doc),nmc_registration_ref=ref,qualification_ref=ref)),
            ("laboratories",2,dict(laboratory_id=str(lab))),
            ("branches",2,dict(laboratory_id=str(lab),branch_id=str(site))),
        ):
            route = f"/api/v1/admin/{kind}/applications"
            res = await api.post(route,headers=w.h[actor],json=dict(data,evidence_ref=ref))
            assert res.status_code == 200, (kind,res.status_code)
            decision = route+"/"+res.json()["id"]+"/decide"
            action = {"action":"APPROVED","decision_note":"TEST ONLY reviewed evidence"}
            if actor == 6:
                action.update(action="VERIFIED",review_due=(datetime.now(timezone.utc)+timedelta(hours=4)).isoformat())
            assert (await api.post(decision,headers=w.h[actor],json=action)).status_code == 403
            approved = await api.post(decision,headers=headers,json=action)
            assert approved.status_code == 200 and approved.json()["status"] == action["action"], kind
            if actor == 6:
                me = "/api/v1/auth/me"
                assert (await w.api.get(me,headers=w.h[6])).json()["is_doctor_verified"]
                suspended = await api.post(decision,headers=headers,json={"action":"SUSPENDED","decision_note":ref})
                assert suspended.status_code == 200
                assert not (await w.api.get(me,headers=w.h[6])).json()["is_doctor_verified"]
                assert (await api.post(decision,headers=headers,json=action)).status_code == 200
                with psycopg.connect(w.admin) as db:
                    db.execute("UPDATE admin_doctor_verifications SET review_due=now() WHERE doctor_user_id=%s",(doc,))
                assert not (await w.api.get(me,headers=w.h[6])).json()["is_doctor_verified"]
                assert (await api.post(decision,headers=headers,json={"action":"SUSPENDED","decision_note":ref})).status_code == 200
                assert (await api.post(decision,headers=headers,json=action)).status_code == 200
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT booking_sandbox.eligible(%s,%s)",(lab,site)).fetchone()[0]
    print("TEST ONLY independent professional decisions, suspension, expiry and eligibility passed", flush=True)
