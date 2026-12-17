"""TEST ONLY. Actual sandbox app and disposable PostgreSQL."""
import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from uuid import UUID, uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import httpx
import psycopg
import pytest

from aarogen_gateway.delivery import Scope, Worker, Outbox
from aarogen_gateway.simulator import message
from app.core.config import settings
from lab002_acceptance import PASS, world, seeded_world


def enrollment(key):
    return dict(public=key.public_key().public_bytes_raw().hex(),expires=int(time.time())+3600,
                serial="TEST-ONLY-ANALYZER",profile="ASTM-TEST-1")


def mapping(task):
    return dict(source="TEST ONLY LAB-002 fixture",external="FIXTURE",version=1,
                code=task["parameter_code"],unit=task["unit"])


def frame(task,value="11",code="FIXTURE",**options):
    return message(task["barcode"],[(code,value,task["unit"])],**options)


def client(folder,w,registration,key,port=18222,test_ca=None):
    scope=Scope(w.lab.id,w.sites[0].id,UUID(registration["id"]),UUID(registration["credential"]))
    ack=Ed25519PrivateKey.from_private_bytes(bytes.fromhex(os.environ["G2_TEST_ACK_KEY"])).public_key()
    return Worker(Outbox(folder,os.urandom(32),scope.route),scope,key,ack,port,test_ca=test_ca)


def live(w,origin,test_root=None):
    import ssl
    assert settings.ENVIRONMENT=="testing"
    if test_root:
        assert origin=="https://127.0.0.1:18443"
    else:
        assert origin.startswith("http://127.0.0.1:")
    url=w.url+"/gateway"
    with TemporaryDirectory() as folder,httpx.Client(base_url=origin,timeout=20,trust_env=False,verify=ssl.create_default_context(cafile=str(test_root)) if test_root else True) as api:
        confirm=api.post(w.url.split("/branches/")[0]+"/session/confirm",headers=w.h[2],json={"password":PASS})
        assert confirm.status_code==200
        task=api.get(w.url+"/bench",headers=w.h[5]).json()[0]
        key=Ed25519PrivateKey.generate()
        registered=api.post(url+"/register",json=enrollment(key),headers=w.h[2])
        assert registered.status_code==201
        record=registered.json()
        route=url+"/"+record["id"]+"/mappings"
        assert api.post(route,headers=w.h[2],json=mapping(task)).status_code==201
        assert api.post(route+"/FIXTURE/1/approve",headers=w.h[7]).status_code==200
        worker=client(Path(folder)/"queue",w,record,key,int(origin.split(":")[-1]),test_root)
        raw=frame(task)
        assert worker.queue.enqueue(raw)=="PENDING"
        assert worker.queue.stats()=={"PENDING":1}
        assert worker.step()=="ACK"
        # Simulate delivery from a recovered backup after lost confirmation.
        code,reply=worker.post(*worker.request(raw,(1,0),int(time.time())))
        assert code==200 and b"DUPLICATE" in reply
        assert worker.queue.enqueue(frame(dict(task,barcode="BAR-0000000000")))=="PENDING"
        assert worker.step()=="ACK"
        assert worker.queue.stats()=={"ACK":2}
        view=api.get(url,headers=w.h[5]).json()
        assert len(view["holds"])==1 and int(view["machines"][0]["duplicates"])==1
        print("TEST ONLY protected queue, signed delivery, staged, duplicate and sample quarantine passed",flush=True)


async def prepare(w):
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
    return task,booked


@pytest.mark.asyncio
@pytest.mark.parametrize("profile", ["ASTM-TEST-1", "HL7-TEST-1"])
async def test_registration_ingestion_and_isolation(world,tmp_path,profile):
    from functools import partial
    sample_frame = partial(frame, profile=profile)
    w=world
    task,booked=await prepare(w)
    api=w.api
    url=w.url+"/gateway"
    key=Ed25519PrivateKey.generate()
    data=dict(enrollment(key),profile=profile)
    other=url.replace(str(w.sites[0].id),str(w.sites[1].id))
    assert (await api.post(other+"/register",headers=w.h[2],json=data)).status_code==403
    assert (await api.post(url+"/register",headers=w.h[5],json=data)).status_code==403
    registered=await api.post(url+"/register",headers=w.h[2],json=data)
    assert registered.status_code==201
    registration=registered.json()
    worker=client(tmp_path/"box",w,registration,key)
    machine=url+"/"+registration["id"]
    route=machine+"/mappings"
    assert (await api.post(route,json=mapping(task),headers=w.h[2])).status_code==201
    approve=route+"/FIXTURE/1/approve"
    assert (await api.post(approve,headers=w.h[2])).status_code==403
    assert (await api.post(approve,headers=w.h[7])).status_code==200
    raw=sample_frame(task)
    async def post(source=raw,expected=200,path=None,stamp=None):
        body,headers=worker.request(source,(1,0),stamp or int(time.time()))
        res=await api.post(path or worker.scope.route,content=body,headers=headers)
        assert res.status_code==expected
        if expected==200:
            return res.json()["outcome"]
    body,proof=worker.request(raw,(1,0),int(time.time()))
    assert (await api.post(worker.scope.route,content=body+b" ",headers=proof)).status_code==401
    await post(expected=401,stamp=1)
    await post(expected=401,path=worker.scope.route.replace(url,other))
    await post(expected=401,path=worker.scope.route.replace(str(w.lab.id),str(uuid4())))
    assert (await api.post(worker.scope.route,content=b"X"*8193)).status_code==413
    _,headers=worker.request(raw,(1,0),int(time.time()))
    assert (await api.get(url,headers=headers)).status_code in (401,403)
    assert (await api.get(w.url+"/bench",headers=headers)).status_code in (401,403)
    assert (await api.get(url,headers=w.h[3])).status_code==403
    assert (await api.get(other,headers=w.h[5])).status_code==403
    async with seeded_world() as outside:
        assert (await api.get(url,headers=outside.h[2])).status_code==403
        assert (await api.get(outside.url+"/gateway",headers=w.h[5])).status_code==403
    assert sorted(await asyncio.gather(post(),post(),post()))==["DUPLICATE","DUPLICATE","STAGED"]
    for sample in [raw.replace(b"|11|",b"|12|"),sample_frame(task,code="UNKNOWN"),b"invalid",
                   sample_frame(task,serial="TEST-ONLY-OTHER"),sample_frame(task,stamp=int(time.time())-60),
                   sample_frame(dict(task,barcode="BAR-0000000000")),sample_frame(dict(task,unit="UNSUPPORTED"))]:
        assert await post(sample)=="QUARANTINED"
    view=(await api.get(url,headers=w.h[5])).json()
    assert {x["reason"] for x in view["holds"]}=={"MAPPING","SAMPLE_OR_ORDER","ASSOCIATION","CONFLICT",
                                               "OUT_OF_ORDER","UNIT","INVALID_FRAME"}
    hold=url+"/quarantine/"+view["holds"][0]["id"]+"/dismiss"
    reason={"reason":"TEST ONLY reviewed mismatch"}
    assert (await api.post(hold,headers=w.h[5],json=reason)).status_code==403
    assert (await api.post(hold,headers=w.h[7],json={})).status_code==422
    assert (await api.post(hold,headers=w.h[7],json=reason)).status_code==200
    assert (await api.post(hold,headers=w.h[7],json=reason)).status_code==409
    work=(await api.get(url+"/worklist",headers=w.h[5])).json()
    assert len(work)==1 and work[0]["observed"]=="11" and work[0]["duplicates"]==2
    enter=url+"/worklist/"+task["result_id"]+"/enter"
    assert (await api.post(enter,headers=w.h[3])).status_code==403
    assert (await api.post(enter,headers=w.h[5])).status_code==200
    assert (await api.post(enter,headers=w.h[5])).status_code==409
    # No approved policy. Staging cannot authorize technical verification.
    review=w.url+"/bench/"+task["barcode"]+"/review"
    assert (await api.post(review,headers=w.h[5],json={"result_ids":[task["result_id"]]})).status_code==409
    fresh=Ed25519PrivateKey.generate()
    change=dict(public=enrollment(fresh)["public"],expires=int(time.time())+3600)
    update=await api.post(machine+"/rotate",json=change,headers=w.h[2])
    assert update.status_code==200
    await post(expected=401)
    worker=client(tmp_path/"fresh",w,{**registration,**update.json()},fresh)
    assert await post()=="DUPLICATE"
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT count(*) FROM audit_events WHERE event_type LIKE 'G2_%%' AND laboratory_id=%s",(w.lab.id,)).fetchone()[0]>=15
        assert raw not in db.execute("SELECT source FROM gateway_test.frame WHERE machine=%s LIMIT 1",(registration["id"],)).fetchone()[0]
        db.execute("UPDATE gateway_test.machine SET expires=now()-interval '1 minute' WHERE id=%s",(registration["id"],))
    await post(expected=401)
    assert (await api.post(machine+"/revoke",json=reason,headers=w.h[2])).status_code==200
    await post(expected=401)
    replacement=Ed25519PrivateKey.generate()
    new=await api.post(url+"/register",headers=w.h[2],json=dict(enrollment(replacement),profile=profile))
    assert new.status_code==201
    worker=client(tmp_path/"next",w,new.json(),replacement)
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE booking_sandbox.analyzer_binding SET revoked_at=now() WHERE lab=%s AND site=%s",
                   (w.lab.id,w.sites[0].id))
        assert db.execute("SELECT bool_or(binding_live) FROM gateway_test.machine WHERE lab=%s",(w.lab.id,)).fetchone()==(False,)
    await post(expected=401)
    with psycopg.connect(os.environ["DATABASE_URL"].replace("+asyncpg","").replace("+psycopg","")) as db:
        assert db.execute("SELECT current_user").fetchone()[0]=="medconnect_app_user"
        assert db.execute("SELECT count(*) FROM gateway_test.frame").fetchone()[0]==0
        db.execute("SELECT set_config('app.current_tenant_id',%s,true), set_config('app.gateway_site',%s,true)",
                   (str(w.lab.id),str(w.sites[1].id)))
        assert db.execute("SELECT count(*) FROM gateway_test.frame").fetchone()[0]==0
        db.execute("SELECT set_config('app.gateway_site',%s,true)",(str(w.sites[0].id),))
        assert db.execute("SELECT count(*) FROM gateway_test.frame").fetchone()[0]==8
        assert db.execute("SELECT count(*) FROM pg_class WHERE relnamespace='gateway_test'::regnamespace AND relforcerowsecurity").fetchone()[0]==6

@pytest.mark.asyncio
async def test_print_rights_and_reprint(world):
    w=world
    task,booked=await prepare(w)
    api=w.api
    base=w.url+"/print/"
    path=base+"request/"+booked["id"]
    data=dict(kind="LABEL",printer="TEST_ONLY_VIRTUAL",reference=task["barcode"],copies=1,reprint=False,confirm=True)
    async def post(payload,status,actor=3,route=path):
        response=await api.post(route,headers=w.h[actor],json=payload)
        assert response.status_code==status
        return response.json()
    await post(data,403,5)
    await post(data,403,route=path.replace(str(w.sites[0].id),str(w.sites[1].id)))
    for bad in [dict(printer="FILE"),dict(kind="FILE"),dict(reference="file:///C:"),dict(copies=3),dict(confirm=False)]:
        await post(data|bad,422)
    await post(data|dict(reference="BAR-FFFFFFFFFF"),404)
    await post(data|dict(kind="INVOICE",reference=str(uuid4())),404)
    await post(data|dict(kind="REPORT",reference=str(uuid4())),403)
    async def finish(job,action="submit",status=200,actor=3):
        return await post({},status,actor,base+job["id"]+"/"+action)
    original=await post(data,201)
    assert original["image"].startswith("iVBOR")
    await finish(original,status=404,actor=5)
    assert (await finish(original,"cancel"))["state"]=="CANCELLED"
    await finish(original,status=404)
    one,two=await post(data,201),await post(data,201)
    assert (await finish(one))["state"]=="VIRTUAL"
    assert (await finish(two))["state"]=="FAILED"
    await post(data,409)
    duplicate=await post(data|dict(reprint=True),201)
    assert duplicate["digest"]==original["digest"]
    assert (await finish(duplicate))["state"]=="VIRTUAL"
    assert (await finish(await post(data|dict(kind="BARCODE"),201)))["state"]=="VIRTUAL"
    intake=w.url+"/bookings/"+booked["id"]
    assert (await api.post(intake+"/invoice",headers=w.h[3])).is_success
    assert (await api.post(intake+"/payment",headers=w.h[3],json={"amount":"100.50","mode":"CASH",
                                                               "request_id":str(uuid4())})).is_success
    detail=(await api.get(intake+"/workflow",headers=w.h[3])).json()
    for kind,ref in [("INVOICE",detail["invoice_id"]),("RECEIPT",detail["receipt_ids"][0])]:
        assert (await finish(await post(data|dict(kind=kind,reference=ref),201)))["state"]=="VIRTUAL"
    with psycopg.connect(w.admin) as db:
        events={r[0] for r in db.execute("SELECT event_type FROM audit_events WHERE laboratory_id=%s",(w.lab.id,))}
        assert {"G2_PRINT_REQUEST","G2_PRINT_CANCELLED","G2_PRINT_FAILED","G2_PRINT_VIRTUAL"}<=events
