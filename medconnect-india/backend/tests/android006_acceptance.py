"""TEST ONLY ANDROID-006 real PostgreSQL, HTTP, leases and isolated transports."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import time
from uuid import uuid4

import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.database import AsyncSessionLocal
from app.services.notifications import Receipt, run_once, confirm_test_receipt
from lab002_acceptance import world, seeded_world, activate_test_factor, PASS

pytestmark=pytest.mark.asyncio
BASE="/api/v1/lab-booking/mobile"
INBOX=BASE+"/inbox"
PATIENT={"workspace":"PATIENT"}
DOCTOR={"workspace":"DOCTOR"}


async def feed(w,index=0,scope=PATIENT):
    r=await w.api.get(INBOX,params=scope,headers=w.h[index])
    assert r.status_code==200
    return r.json()


async def test_scopes_and_read(world):
    w=world
    assert (await w.api.get(INBOX,params=PATIENT)).status_code==401
    assert (await w.api.get(INBOX,params=DOCTOR,headers=w.h[6])).status_code==403
    assert (await w.api.get(BASE+"/version")).json()["latest"]>=9
    desk=dict(workspace="RECEPTIONIST",lab=str(w.lab.id),site=str(w.sites[0].id))
    create=await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)
    assert create.status_code==200
    await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)
    page=await feed(w)
    assert page["unread"]==1 and page["total"]==1 and page["items"][0]["kind"]=="BOOKING_CONFIRMED"
    ref=page["items"][0]["id"]
    assert (await feed(w,1))["total"]==0
    assert (await w.api.post(INBOX+"/"+ref+"/open",params=PATIENT,headers=w.h[1])).status_code==404
    assert (await w.api.post(INBOX+"/read",params=PATIENT,headers=w.h[0],
            json={"ids":[ref,str(uuid4())],"read":True})).status_code==404
    assert (await feed(w))["unread"]==1
    for state in [True,False]:
        assert (await w.api.post(INBOX+"/read",params=PATIENT,headers=w.h[0],
                json={"ids":[ref],"read":state})).status_code==200
        assert (await feed(w))["unread"]==int(not state)
    assert (await w.api.post(INBOX+"/"+ref+"/open",params=PATIENT,headers=w.h[0])).json()=={"route":"bookings"}
    staff=await feed(w,3,desk)
    assert staff["total"]==2
    assert (await w.api.get(INBOX,params={**desk,"site":str(w.sites[1].id)},headers=w.h[3])).status_code==403
    async with seeded_world() as other:
        assert (await w.api.get(INBOX,params=desk,headers=other.h[3])).status_code==403
    assert (await w.api.post(INBOX+"/"+ref+"/open",params=desk,headers=w.h[3])).status_code==404
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE laboratory_memberships SET is_active=false WHERE user_id=%s",(w.users[3].id,))
    assert (await w.api.get(INBOX,params=desk,headers=w.h[3])).status_code==403
    async with AsyncSessionLocal() as db:
        assert await db.scalar(text("SELECT current_user"))=="medconnect_app_user"
        assert await db.scalar(text("SELECT count(id) FROM mobile_notice.inbox"))==0
        with pytest.raises(DBAPIError):
            await db.scalar(text("SELECT mobile_notice.take()"))


async def test_devices_and_retired_sessions(world):
    w=world
    body={"installation":str(uuid4()),"token":"synthetic_"+uuid4().hex}
    url=BASE+"/devices"
    assert (await w.api.put(url,json=body,headers=w.h[0])).json()["registered"]
    assert (await w.api.put(url,json=body,headers=w.h[1])).status_code==409
    assert (await w.api.put(url,json={**body,"installation":str(uuid4())},headers=w.h[1])).status_code==409
    changed={**body,"token":"refresh_"+uuid4().hex}
    assert (await w.api.put(url,json=changed,headers=w.h[0])).status_code==200
    assert (await w.api.put(url,json={**body,"installation":str(uuid4())},headers=w.h[0])).status_code==200
    with psycopg.connect(w.admin) as db:
        stored=db.execute("SELECT sealed FROM mobile_notice.device WHERE owner=%s",(w.users[0].id,)).fetchall()
        assert len(stored)==2 and changed["token"] not in str(stored)
    assert (await w.api.post("/api/v1/auth/logout",headers=w.h[0])).status_code in (200,204)
    assert (await w.api.get(INBOX,headers=w.h[0],params=PATIENT)).status_code==401
    with psycopg.connect(w.admin) as db:
        assert not db.execute("SELECT FROM mobile_notice.device WHERE owner=%s",(w.users[0].id,)).fetchall()
    assert (await w.api.put(url,json=changed,headers=w.h[1])).status_code==200
    assert (await w.api.delete(url+"/"+body["installation"],headers=w.h[1])).status_code==200


async def test_scheduling_and_preferences(world):
    w=world
    await activate_test_factor(w.api,w.h[6],PASS)
    start=(datetime.now(timezone.utc)+timedelta(days=2)).replace(second=0,microsecond=0)
    slots=[]
    for i in range(2):
        at=start+timedelta(minutes=60*i)
        slot=await w.api.post("/api/v1/doctors/availability",headers=w.h[6],json={
            "slot_start":at.isoformat(),"slot_end":(at+timedelta(minutes=30)).isoformat(),"timezone_name":"Asia/Kolkata"})
        assert slot.status_code==201
        slots.append(slot.json()["id"])
    base="/api/v1/appointments/doctors"
    appointment=await w.api.post(base,headers=w.h[0],json={"slot_id":slots[0],"reason":"TEST ONLY"})
    assert appointment.status_code==201
    previous=appointment.json()["id"]
    changed=await w.api.post(f"{base}/{previous}/reschedule",headers=w.h[0],json={"new_slot_id":slots[1],"reason":"TEST ONLY"})
    assert changed.status_code==201
    new=changed.json()["id"]
    assert (await w.api.post(f"{base}/{new}/cancel",headers=w.h[0],json={"reason":"TEST ONLY"})).status_code==200
    with psycopg.connect(w.admin) as db:
        assert db.execute("""SELECT count(*) FROM mobile_notice.inbox WHERE owner=%s AND closed
          AND kind='APPOINTMENT_REMINDER' AND expires=due+interval '60 minutes'""",(w.users[0].id,)).fetchone()[0]==2
    for index,query in ((0,PATIENT),(6,DOCTOR)):
        events={x["kind"] for x in (await feed(w,index,query))["items"]}
        assert events=={"APPOINTMENT_CONFIRMED","APPOINTMENT_RESCHEDULED","APPOINTMENT_CANCELLED"}


async def test_consent(world):
    w=world
    await activate_test_factor(w.api,w.h[6],PASS)
    assert (await w.api.post(f"/api/v1/consent/{w.consent}/revoke",headers=w.h[0])).status_code==200
    booking=await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)
    assert booking.status_code==200
    intake=await w.api.post(w.url+"/bookings/"+booking.json()["id"]+"/check-in",headers=w.h[3],
                json={"health_id":w.patients[0].permanent_patient_id})
    assert intake.status_code==200
    body=dict(permanent_patient_id=w.patients[0].permanent_patient_id,disclosing_laboratory_id=str(w.lab.id),
              purpose="TEST ONLY",duration_hours=1,scope="FULL_HISTORY")
    result=await w.api.post("/api/v1/doctors/consent-requests",headers=w.h[6],json=body)
    assert result.status_code==201
    assert (await feed(w))["items"][0]["kind"]=="CONSENT_PENDING"
    root="/api/v1/consent/"+result.json()["id"]
    for action,kind in [("approve","CONSENT_ACTIVE"),("revoke","CONSENT_REVOKED")]:
        assert (await w.api.post(root+"/"+action,headers=w.h[0],json={"clinical_access":True} if action=="approve" else {})).status_code==200
        assert (await feed(w,6,DOCTOR))["items"][0]["kind"]==kind


class SyntheticTransport:
    def __init__(self):
        self.calls=[]
        self.result="FAILED"

    def submit(self,*,channel,target,payload,idempotency):
        assert set(payload)=={"ref","message"}
        assert payload["message"]=="आपके खाते में एक नया अपडेट है। AAROGEN में साइन इन करें।"
        self.calls.append((channel,idempotency))
        return Receipt(self.result,str(idempotency) if self.result=="PROVIDER_ACCEPTED" else None)


async def test_outbox_retry_and_rollback(world):
    w=world
    current=await w.api.put(BASE+"/preferences",headers=w.h[0],json={"email":True,"language":"hi"})
    assert current.json()["email"] and not (await w.api.get(BASE+"/preferences",headers=w.h[1])).json()["email"]
    with psycopg.connect(w.admin) as db:
        with db.transaction(force_rollback=True):
            db.execute("SELECT set_config('app.android006','on',true)")
            db.execute("UPDATE consent_grants SET status='REVOKED' WHERE id=%s",(w.consent,))
            assert db.execute("SELECT FROM mobile_notice.inbox WHERE owner=%s",(w.users[0].id,)).fetchone() is not None
    assert (await feed(w))["total"]==0
    created=await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)
    assert created.status_code==200
    transport=SyntheticTransport()
    def attempt(_):
        with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"],autocommit=True) as worker:
            assert worker.execute("SELECT current_user").fetchone()[0]=="aarogen_notification_worker"
            return run_once(worker,transport)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt,range(2)))==[False,True]
    assert len(transport.calls)==1
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT state FROM mobile_notice.outbox WHERE id=%s",(transport.calls[0][1],)).fetchone()[0]=="FAILED"
        db.execute("UPDATE mobile_notice.outbox SET available=now() WHERE id=%s",(transport.calls[0][1],))
    transport.result="PROVIDER_ACCEPTED"
    assert attempt(None) and transport.calls[0]==transport.calls[1]
    job=str(transport.calls[0][1])
    stamp=int(time.time())
    secret=os.urandom(32)
    proof=hmac.new(secret,f"{stamp}.{job}.DELIVERED".encode(),hashlib.sha256).hexdigest()
    with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"],autocommit=True) as worker:
        assert not confirm_test_receipt(worker,job,stamp,"invalid",secret)
        assert confirm_test_receipt(worker,job,stamp,proof,secret)
        assert not confirm_test_receipt(worker,job,stamp,proof,secret)
    assert (await w.api.put(BASE+"/preferences",headers=w.h[0],json={"email":False})).status_code==200
    assert (await w.api.post(w.url+"/bookings/"+created.json()["id"]+"/cancel",
              json={"reason":"TEST ONLY cancellation"},headers=w.h[0])).status_code==200
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT closed FROM mobile_notice.inbox WHERE kind='BOOKING_REMINDER' AND owner=%s",(w.users[0].id,)).fetchone()==(True,)
        assert db.execute("SELECT count(*) FROM mobile_notice.attempt WHERE job=%s",(job,)).fetchone()==(2,)

async def test_dispatch_rechecks_lease_and_account_without_user_read(world):
    from app.services.notifications import revalidate_dispatch_authorization
    w = world
    assert (await w.api.put(BASE+"/preferences", headers=w.h[0], json={"email":True})).status_code == 200
    assert (await w.api.post(w.url+"/bookings", headers=w.h[0], json=w.payload)).status_code == 200
    with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"], autocommit=True) as worker:
        assert worker.execute("""SELECT has_table_privilege(current_user,'public.users','SELECT'),
            has_function_privilege('medconnect_app_user',
            'mobile_notice.dispatch_allowed(uuid,uuid,uuid,uuid,text,text)','EXECUTE')""").fetchone() == (False,False)
        job = worker.execute("SELECT mobile_notice.take()").fetchone()[0]
        assert revalidate_dispatch_authorization(worker,job)
        for field in ("job","lease","target","ref"):
            assert not revalidate_dispatch_authorization(worker, job | {field:str(uuid4())})
        with psycopg.connect(w.admin) as db:
            db.execute("UPDATE users SET is_active=false WHERE id=%s",(w.users[0].id,))
        assert not revalidate_dispatch_authorization(worker,job)


async def test_invalid_device_and_dead_letter(world):
    w=world
    transport=SyntheticTransport()
    transport.result="INVALID_DEVICE"
    prefs={"push":True,"language":"hi"}
    assert (await w.api.put(BASE+"/preferences",headers=w.h[0],json=prefs)).status_code==200
    registered=await w.api.put(BASE+"/devices",headers=w.h[0],json={
       "installation":str(uuid4()),"token":"synthetic_"+uuid4().hex})
    assert registered.status_code==200
    assert (await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)).status_code==200
    with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"],autocommit=True) as db:
        assert run_once(db,transport)
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT count(*) FROM mobile_notice.device WHERE owner=%s",(w.users[0].id,)).fetchone()==(0,)


async def test_revoked_desk_drops_pending_sms(world):
    w=world
    assert (await w.api.put(BASE+"/preferences",headers=w.h[3],json={"sms":True,"language":"hi"})).status_code==200
    assert (await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)).status_code==200
    with psycopg.connect(w.admin) as db:
        def states():
            return db.execute("""SELECT state FROM mobile_notice.outbox j
                JOIN mobile_notice.inbox i ON j.notice=i.id WHERE i.owner=%s AND j.channel='sms'""",
                (w.users[3].id,)).fetchall()
        assert states()==[("QUEUED",)]*2
        db.execute("UPDATE laboratory_memberships SET is_active=false WHERE user_id=%s",(w.users[3].id,))
        db.commit()
        transport=SyntheticTransport()
        with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"],autocommit=True) as worker:
            assert not run_once(worker,transport)
        assert not transport.calls and states()==[("EXPIRED",)]*2


async def test_worker_lease_and_retry_exhaustion(world):
    w=world
    assert (await w.api.put(BASE+"/preferences",headers=w.h[0],json={"sms":True,"language":"hi"})).status_code==200
    assert (await w.api.post(w.url+"/bookings",headers=w.h[0],json=w.payload)).status_code==200
    transport=SyntheticTransport()
    with psycopg.connect(os.environ["MOBILE_TEST_WORKER_URL"],autocommit=True) as worker, psycopg.connect(w.admin,autocommit=True) as db:
        stale=worker.execute("SELECT mobile_notice.take()").fetchone()[0]
        job=stale["job"]
        started=time.perf_counter()
        cpu=time.process_time()
        for count in range(2,6):
            db.execute("UPDATE mobile_notice.outbox SET available=now()-interval '1 second' WHERE id=%s",(job,))
            assert run_once(worker,transport)
            assert not worker.execute("SELECT mobile_notice.finish(%s,'PROVIDER_ACCEPTED','TEST_ONLY')",
                                      (stale["lease"],)).fetchone()[0]
            state,runs=db.execute("SELECT state,runs FROM mobile_notice.outbox WHERE id=%s",(job,)).fetchone()
            assert runs==count and state==("DEAD_LETTER" if count==5 else "FAILED")
        print(f"TEST ONLY four SMS retry passes incl fixture queries, wall_ms={(time.perf_counter()-started)*1000:.1f}, process_cpu_ms={(time.process_time()-cpu)*1000:.1f}")
        assert len(transport.calls)==4 and len(set(transport.calls))==1
        assert not run_once(worker,transport)
        assert db.execute("SELECT outcome FROM mobile_notice.attempt WHERE job=%s ORDER BY run",
                          (job,)).fetchall()==[("LEASE_EXPIRED",)]+[("FAILED",)]*4
        assert db.execute("SELECT state FROM mobile_notice.outbox WHERE id=%s",(transport.calls[0][1],)).fetchone()==("DEAD_LETTER",)


async def test_badge_filtered_before_authorization_cost(world):
    """TEST ONLY. Compare old page query with the actual badge query under FORCE RLS."""
    from app.booking.mobile import BADGE_SQL, PAGE_SQL

    w = world
    uid = w.users[0].id
    # Seed data only, never measure as the fixture owner.
    with psycopg.connect(w.admin) as seed:
        sid = seed.execute("""SELECT id FROM user_sessions WHERE user_id=%s AND NOT is_revoked
                              AND expires_at>now() LIMIT 1""", (uid,)).fetchone()[0]
        seed.execute("""INSERT INTO mobile_notice.inbox(event_key,owner,workspace,patient,resource,kind,
                        category,route,read_at)
                        SELECT 'TEST ONLY/'||i,u.id,'PATIENT',u.global_patient_id,gen_random_uuid(),
                        'BOOKING_CONFIRMED','booking','bookings',CASE WHEN mod(i,8)<>0 THEN now() END
                        FROM generate_series(1,512) i CROSS JOIN users u WHERE u.id=%s""", (uid,))
    params = dict(uid=uid, cat="", lim=1, off=0)
    async with AsyncSessionLocal() as db:
        assert await db.scalar(text("SELECT current_user")) == "medconnect_app_user"
        assert await db.scalar(text("SELECT row_security_active('mobile_notice.inbox')"))
        await db.execute(text("""SELECT set_config('app.actor_id',:owner,true),
            set_config('app.session_id',:sid,true),set_config('app.mobile_workspace','PATIENT',true)"""),
            {"owner": str(uid), "sid": str(sid)})
        times = {"page": [], "badge": []}
        for _ in range(5):
            for label, sql in (("page", PAGE_SQL), ("badge", BADGE_SQL)):
                result = await db.execute(text(sql),params)
                assert result.mappings().one()["unread"] == 64
                plan = await db.scalar(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+sql),params)
                times[label].append(plan[0]["Execution Time"])
        for label, values in times.items():
            print("TEST ONLY RLS",label,"ms",values,"median",sorted(values)[2])
    response = await w.api.get(INBOX,headers=w.h[0],params={**PATIENT,"count_only":True})
    assert response.json()=={"unread":64}
    assert "no-store" in response.headers["cache-control"]
    assert (await w.api.get(INBOX,headers=w.h[1],params={**PATIENT,"count_only":True})).json()=={"unread":0}



async def test_restarted_process_reclaims_one_pending_job(world):
    """A process exits after leasing. A fresh restricted process resumes once."""
    import subprocess
    import sys
    from integration_stage import clean_env

    w = world
    assert (await w.api.put(BASE+"/preferences", headers=w.h[0],
                            json={"email": True, "language": "hi"})).status_code == 200
    assert (await w.api.post(w.url+"/bookings", headers=w.h[0], json=w.payload)).status_code == 200
    worker_url = os.environ["MOBILE_TEST_WORKER_URL"]
    with psycopg.connect(worker_url, autocommit=True) as worker:
        lease = worker.execute("SELECT mobile_notice.take()").fetchone()[0]
    assert lease and lease["channel"] == "email"
    job = lease["job"]
    with psycopg.connect(w.admin, autocommit=True) as db:
        db.execute("UPDATE mobile_notice.outbox SET available=now()-interval '1 second' WHERE id=%s", (job,))
        env = clean_env() | dict(ENVIRONMENT="testing", INTEGRATION_JOB="TEST_ONLY",
                                 TEST_WORKER_ONCE="1", MOBILE_TEST_WORKER_URL=worker_url)
        for expected in (True, False):
            run = await asyncio.to_thread(subprocess.run, [sys.executable, "-m", "app.integration_worker"],
                                          env=env, capture_output=True, text=True, timeout=60, check=True)
            assert f"TEST ONLY synthetic job processed {expected}" in run.stdout
        state = db.execute("SELECT state,runs,provider_id FROM mobile_notice.outbox WHERE id=%s", (job,)).fetchone()
        assert state == ("PROVIDER_ACCEPTED", 2, "TEST_ONLY_"+job.replace("-", ""))
        attempts = db.execute("SELECT outcome FROM mobile_notice.attempt WHERE job=%s ORDER BY run", (job,)).fetchall()
        assert attempts == [("LEASE_EXPIRED",), ("PROVIDER_ACCEPTED",)]
    print("TEST ONLY restricted process reclaimed one expired lease and restart found no duplicate")
