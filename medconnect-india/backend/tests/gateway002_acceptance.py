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
from aarogen_gateway.protocol import ORDERED, PROFILES
from app.core.config import settings
from lab002_acceptance import PASS, world, seeded_world


def enrollment(key):
    return dict(public=key.public_key().public_bytes_raw().hex(),expires=int(time.time())+3600,
                serial="TEST-ONLY-ANALYZER",profile="ASTM-TEST-1")


def mapping(task):
    return dict(source="TEST ONLY LAB-002 fixture",external="FIXTURE",version=1,
                code=task["parameter_code"],unit=task["unit"])


def frame(task,value="11",code="FIXTURE",**options):
    if options.get("profile") in ORDERED:
        options.setdefault("order",task["order_id"])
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
        registered=api.post(url+"/register",json=dict(enrollment(key),profile="HL7-TEST-2",
                            display_name="TEST ONLY virtual gateway"),headers=w.h[2])
        assert registered.status_code==201
        record=registered.json()
        route=url+"/"+record["id"]+"/mappings"
        assert api.post(route,headers=w.h[2],json=mapping(task)).status_code==201
        assert api.post(route+"/FIXTURE/1/approve",headers=w.h[7]).status_code==200
        worker=client(Path(folder)/"queue",w,record,key,int(origin.split(":")[-1]),test_root)
        raw=frame(task,profile="HL7-TEST-2")
        assert worker.queue.enqueue(raw)=="PENDING"
        assert worker.queue.stats()=={"PENDING":1}
        assert worker.step()=="ACK"
        # Simulate delivery from a recovered backup after lost confirmation.
        code,reply=worker.post(*worker.request(raw,(1,0),int(time.time())))
        assert code==200 and b"DUPLICATE" in reply
        assert worker.queue.enqueue(frame(dict(task,barcode="BAR-0000000000"),profile="HL7-TEST-2"))=="PENDING"
        assert worker.step()=="ACK"
        assert worker.queue.stats()=={"ACK":2}
        view=api.get(url,headers=w.h[5]).json()
        assert len(view["holds"])==1 and int(view["machines"][0]["duplicates"])==1
        print("TEST ONLY protected queue, signed delivery, staged, duplicate and sample quarantine passed",flush=True)


async def prepare(w):
    reservation = await w.api.post(w.url + "/bookings", json=w.payload, headers=w.h[0])
    assert reservation.status_code == 200, f"TEST ONLY reservation HTTP {reservation.status_code}"
    booked = reservation.json()
    base = w.url + "/bookings/" + booked["id"]
    checked = await w.api.post(
        base + "/check-in",
        json={"health_id": w.patients[0].permanent_patient_id},
        headers=w.h[3],
    )
    assert checked.status_code == 200, f"TEST ONLY check-in HTTP {checked.status_code}"
    order = checked.json()["order_id"]
    workflow = await w.api.get(base + "/workflow", headers=w.h[3])
    assert workflow.status_code == 200, f"TEST ONLY workflow HTTP {workflow.status_code}"
    flow = workflow.json()
    assert flow.get("samples"), "TEST ONLY workflow did not return any samples"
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
async def test_independent_verification_and_observation_history(world):
    from clinical_acceptance001 import verify_authorities
    w=world
    await verify_authorities(w,PASS)
    task,_=await prepare(w)
    route=w.url+"/bench/"+task["barcode"]+"/result"
    tech=w.h[5]
    data={k:task[k] for k in ("barcode","parameter_code","parameter_name","unit")}
    data.update(raw_value="11",numeric_value=11,analyzer_serial="TEST-ONLY-ANALYZER")
    assert (await w.api.post(route,headers=tech,json=dict(data,numeric_value=12))).status_code==422
    assert (await w.api.post(route,headers=tech,json=data)).status_code==200
    data.update(raw_value="12",numeric_value=12)
    assert (await w.api.post(route,headers=tech,json=data)).status_code==409
    data["remark"]="TEST ONLY correction reason"
    assert (await w.api.post(route,headers=tech,json=data)).status_code==200
    assert (await w.api.post(route,headers=tech,json=data)).status_code==409
    url=w.url+"/safety/"+task["order_id"]
    history=(await w.api.get(url,headers=tech)).json()["observation_history"]
    assert [v["evidence"]["value"] for v in history]==["12","11"]
    assert history[0]["evidence"]["previous"]=="11" and history[0]["evidence"]["reason"]==data["remark"]
    assert (await w.api.get(url,headers=w.h[2])).status_code==403
    destination=url+"/"+task["result_id"]
    for kind in ("ESCALATION","IDENTITY_MISMATCH","MISSING_INFORMATION","REJECTED_SAMPLE","CANCELLED_ORDER",
                 "DUPLICATE_RECORD","INCORRECT_BRANCH","REVIEW_REQUIRED","RECOLLECTION_REQUEST"):
        concern={"category":kind,"reason":"TEST ONLY independent review"}
        assert (await w.api.post(destination,headers=tech,json=concern)).status_code==(409 if kind=="ESCALATION" else 201)
        assert (await w.api.post(destination,headers=tech,json=concern)).status_code==409
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT count(*) FROM booking_sandbox.safety_review WHERE family=%s",(task["order_id"],)).fetchone()[0]==8
        assert db.execute("""SELECT bool_and(relforcerowsecurity AND
            NOT has_table_privilege('medconnect_app_user',oid,'UPDATE,DELETE,TRUNCATE'))
            FROM pg_class WHERE relname IN ('safety_review','observation_history')""").fetchone()[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("profile", list(PROFILES))
async def test_registration_ingestion_and_isolation(world,tmp_path,profile):
    from functools import partial
    sample_frame = partial(frame, profile=profile)
    w=world
    task,booked=await prepare(w)
    api=w.api
    url=w.url+"/gateway"
    key=Ed25519PrivateKey.generate()
    data=dict(enrollment(key),profile=profile,display_name="TEST ONLY virtual device",
              manufacturer="TEST ONLY fixture",model="TEST ONLY software")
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
    # Keep the earlier message older than the accepted frame even on a slow restart.
    accepted_time=int(time.time())
    raw=sample_frame(task,stamp=accepted_time)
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
    restart_replays = 2 if profile == "HL7-TEST-2" else 0
    if restart_replays:
        # Two fresh backend processes. Only signed TEST ONLY requests cross stdin.
        import json
        import subprocess
        import sys
        for _ in range(restart_replays):
            packet, headers = worker.request(raw, (1, 0), int(time.time()))
            subprocess.run([sys.executable, "-c", """
import asyncio, httpx, json, sys
from app.booking.app import create_app
from app.core.config import settings
async def replay():
    assert settings.ENVIRONMENT == "testing"
    route, data, proof = json.load(sys.stdin)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app()),base_url="http://testserver") as api:
        response = await api.post(route, content=data.encode("ascii"), headers=proof)
        assert response.status_code == 200 and response.json()["outcome"] == "DUPLICATE"
asyncio.run(replay())
"""], input=json.dumps([worker.scope.route,packet.decode("ascii"),headers]).encode(),
                check=True, timeout=90, stdout=subprocess.DEVNULL)
    for sample in [raw.replace(b"|11|",b"|12|"),sample_frame(task,code="UNKNOWN"),b"invalid",
                   sample_frame(task,serial="TEST-ONLY-OTHER"),sample_frame(task,stamp=accepted_time-60),
                   sample_frame(dict(task,barcode="BAR-0000000000")),sample_frame(dict(task,unit="UNSUPPORTED"))]:
        assert await post(sample)=="QUARANTINED"
    view=(await api.get(url,headers=w.h[5])).json()
    [device]=view["machines"]
    assert device["messages"]==8 and device["last_accepted"] and device["last_error"]
    assert device["display_name"]==data["display_name"] and device["model"]==data["model"]
    assert "credential" not in device and "verify_key" not in device
    assert all(x["site"]==str(w.sites[0].id) and x["mapping_status"] for x in view["holds"])
    assert {x["reason"] for x in view["holds"]}=={"MAPPING","SAMPLE_OR_ORDER","ASSOCIATION","CONFLICT",
                                               "OUT_OF_ORDER","UNIT","INVALID_FRAME"}
    hold=url+"/quarantine/"+view["holds"][0]["id"]+"/dismiss"
    reason={"reason":"TEST ONLY reviewed mismatch"}
    assert (await api.post(hold,headers=w.h[5],json=reason)).status_code==403
    assert (await api.post(hold,headers=w.h[7],json={})).status_code==422
    assert (await api.post(hold,headers=w.h[7],json=reason)).status_code==200
    assert (await api.post(hold,headers=w.h[7],json=reason)).status_code==409
    work=(await api.get(url+"/worklist",headers=w.h[5])).json()
    assert work[0]["order_id"]==task["order_id"] and work[0]["mapping_status"]=="APPROVED"
    assert work[0]["source_status"]==("F" if profile in ORDERED else None)
    if profile in ORDERED:
        assert await post(sample_frame(task,order=uuid4()))=="QUARANTINED"
        assert await post(sample_frame(task,status="P"))=="QUARANTINED"
        reasons=[r["reason"] for r in (await api.get(url,headers=w.h[5])).json()["holds"]]
        assert reasons.count("SAMPLE_OR_ORDER")==2 and reasons.count("INVALID_FRAME")==2
    assert len(work)==1 and work[0]["observed"]=="11"
    assert work[0]["duplicates"] == 2 + restart_replays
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
    retired=dict(public=data["public"],expires=change["expires"])
    assert (await api.post(machine+"/rotate",json=retired,headers=w.h[2])).status_code==409
    await post(expected=401)
    worker=client(tmp_path/"fresh",w,{**registration,**update.json()},fresh)
    assert await post()=="DUPLICATE"
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT count(*) FROM audit_events WHERE event_type LIKE 'G2_%%' AND laboratory_id=%s",(w.lab.id,)).fetchone()[0]>=15
        assert raw not in db.execute("SELECT source FROM gateway_test.frame WHERE machine=%s LIMIT 1",(registration["id"],)).fetchone()[0]
        db.execute("UPDATE gateway_test.machine SET expires=now()-interval '1 minute' WHERE id=%s",(registration["id"],))
    await post(expected=401)
    assert (await api.post(machine+"/revoke",json=reason,headers=w.h[2])).status_code==200
    # Isolate the revocation check from the previous expiry test.
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE gateway_test.machine SET expires=now()+interval '1 hour' WHERE id=%s",
                   (registration["id"],))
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
        assert db.execute("SELECT count(*) FROM gateway_test.frame").fetchone()[0]==(10 if profile in ORDERED else 8)
        assert db.execute("SELECT count(*) FROM gateway_test.key_history WHERE machine=%s",(registration["id"],)).fetchone()==(2,)
        assert db.execute("SELECT count(*) FROM pg_class WHERE relnamespace='gateway_test'::regnamespace AND relforcerowsecurity").fetchone()[0]==7
        assert not db.execute("SELECT has_table_privilege(current_user,'gateway_test.key_history','UPDATE,DELETE')").fetchone()[0]

@pytest.mark.asyncio
async def test_print_rights_and_reprint(world):
    from base64 import b64decode
    from io import BytesIO
    from PIL import Image
    from reportlab.graphics.barcode.code128 import Code128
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
    with Image.open(BytesIO(b64decode(original["image"],validate=True))) as png:
        assert png.size==(780,340)
        code=Code128(task["barcode"])
        code.validate()
        code.encode()
        expected=[bar.isupper() for bar in code.decompose() for _ in range((ord(bar.lower())-96)*2)]
        assert [png.getpixel((40+x,165))==(0,0,0) for x in range(len(expected))] == expected
        assert len(set(png.crop((512,40,715,243)).getdata()))==2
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
    assert (await finish(await post(data|dict(kind="BOOKING",reference=booked["id"]),201)))["state"]=="VIRTUAL"
    await post(data|dict(kind="BOOKING",reference=str(uuid4())),404)
    await post(data|dict(kind="RECEIPT",reference="-"*36),422)
    intake=w.url+"/bookings/"+booked["id"]
    assert (await api.post(intake+"/invoice",headers=w.h[3])).is_success
    before=(await api.get(intake+"/workflow",headers=w.h[3])).json()
    assert before["payment_status"]=="UNPAID" and not before["receipt_ids"] and not before["refund_ids"]
    for kind in ("RECEIPT","REFUND"):
        await post(data|dict(kind=kind,reference=before["invoice_id"]),404)
    assert (await api.post(intake+"/payment",headers=w.h[3],json={"amount":"100.50","mode":"CASH",
                                                               "request_id":str(uuid4())})).is_success
    detail=(await api.get(intake+"/workflow",headers=w.h[3])).json()
    for kind,ref in [("INVOICE",detail["invoice_id"]),("RECEIPT",detail["receipt_ids"][0])]:
        assert (await finish(await post(data|dict(kind=kind,reference=ref),201)))["state"]=="VIRTUAL"
    with psycopg.connect(w.admin) as db:
        events={r[0] for r in db.execute("SELECT event_type FROM audit_events WHERE laboratory_id=%s",(w.lab.id,))}
        assert {"G2_PRINT_REQUEST","G2_PRINT_CANCELLED","G2_PRINT_FAILED","G2_PRINT_VIRTUAL"}<=events


@pytest.mark.asyncio
async def test_card_does_not_authenticate_an_expired_session(world):
    w=world
    lookup=w.url+"/resolve-card"
    card={"pid":w.patients[0].permanent_patient_id}
    resolved=await w.api.post(lookup,headers=w.h[3],json=card)
    assert resolved.status_code==200 and resolved.json()["consent_required"]
    with psycopg.connect(w.admin) as db:
        db.execute("UPDATE user_sessions SET expires_at=now()-interval '2 minutes' WHERE user_id=%s",
                   (w.users[3].id,))
    for headers in (w.h[3],{}):
        denied=await w.api.post(lookup,headers=headers,json=card)
        assert denied.status_code in (401,403)
        assert card["pid"] not in denied.text


@pytest.mark.asyncio
async def test_rejected_sample_cannot_transfer_a_staged_value(world,tmp_path):
    w=world
    task,booking=await prepare(w)
    key=Ed25519PrivateKey.generate()
    url=w.url+"/gateway"
    profile="HL7-TEST-2"
    response=await w.api.post(url+"/register",headers=w.h[2],json=enrollment(key)|{"profile":profile})
    assert response.status_code==201
    registration=response.json()
    worker=client(tmp_path/"box",w,registration,key)
    maps=url+"/"+registration["id"]+"/mappings"
    assert (await w.api.post(maps,headers=w.h[2],json=mapping(task))).status_code==201
    assert (await w.api.post(maps+"/FIXTURE/1/approve",headers=w.h[7])).status_code==200
    async def deliver():
        body,headers=worker.request(frame(task,profile=profile),(1,0),int(time.time()))
        response=await w.api.post(worker.scope.route,headers=headers,content=body)
        assert response.status_code==200
        return response.json()["outcome"]
    assert await deliver()=="STAGED"
    work=url+"/worklist"
    [pending]=(await w.api.get(work,headers=w.h[5])).json()
    rejected=await w.api.post(w.url+"/bench/"+task["barcode"]+"/reject",headers=w.h[5],
                              json={"reason":"TEST ONLY rejected sample"})
    assert rejected.status_code==200 and rejected.json()["barcode"]!=task["barcode"]
    assert await deliver()=="QUARANTINED"
    assert (await w.api.get(work,headers=w.h[5])).json()==[]
    assert (await w.api.post(work+"/"+pending["id"]+"/enter",headers=w.h[5])).status_code in (404,409)
    label={"kind":"LABEL","printer":"TEST_ONLY_VIRTUAL","reference":task["barcode"],
           "copies":1,"reprint":False,"confirm":True}
    assert (await w.api.post(w.url+"/print/request/"+booking["id"],headers=w.h[3],json=label)).status_code==404
    with psycopg.connect(w.admin) as db:
        assert db.execute("""SELECT x.entered,r.raw_machine_value FROM gateway_test.slot x
            JOIN test_results r ON r.id=x.result WHERE x.result=%s""",(pending["id"],)).fetchone()==(None,None)


@pytest.mark.asyncio
async def test_latest_approved_mapping_and_stale_order(world,tmp_path):
    w=world
    task,_=await prepare(w)
    key=Ed25519PrivateKey.generate()
    url=w.url+"/gateway"
    info=enrollment(key)
    info["profile"]="ASTM-TEST-2"
    assert (await w.api.post(url+"/register",headers=w.h[2],json=info|{"model":"unverified"})).status_code==422
    registration=(await w.api.post(url+"/register",headers=w.h[2],json=info)).json()
    wk=client(tmp_path/"queue",w,registration,key)
    route=url+"/"+registration["id"]+"/mappings"
    async def send(version):
        body,headers=wk.request(frame(task,profile=info["profile"],version=version),(1,0),int(time.time()))
        result=await w.api.post(wk.scope.route,headers=headers,content=body)
        assert result.status_code==200
        return result.json()["outcome"]
    for version in (1,2):
        data=mapping(task)|{"version":version}
        assert (await w.api.post(route,headers=w.h[2],json=data)).status_code==201
        assert (await w.api.post(route,headers=w.h[2],json=data)).status_code==409
        assert (await w.api.post(f"{route}/FIXTURE/{version}/approve",headers=w.h[7])).status_code==200
        if version==1:
            assert await send(1)=="STAGED"
    assert await send(1)=="QUARANTINED"
    assert (await w.api.get(url+"/worklist",headers=w.h[3])).status_code==403
    [item]=(await w.api.get(url+"/worklist",headers=w.h[5])).json()
    assert item["mapping_status"]=="STALE"
    assert (await w.api.post(url+"/worklist/"+item["id"]+"/enter",headers=w.h[5])).status_code==409
    view=(await w.api.get(url,headers=w.h[5])).json()
    assert [(x["version"],x["status"]) for x in view["mappings"]]==[(2,"APPROVED"),(1,"SUPERSEDED")]
    with psycopg.connect(w.admin) as db:
        assert db.execute("SELECT raw_machine_value FROM test_results WHERE id=%s",(item["id"],)).fetchone()==(None,)
        assert db.execute("SELECT count(*) FROM gateway_test.slot WHERE result=%s AND entered IS NULL",
                          (item["id"],)).fetchone()==(1,)
