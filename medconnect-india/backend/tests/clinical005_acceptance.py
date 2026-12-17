"""TEST ONLY. Fresh PostgreSQL and real FastAPI calls, no external providers."""
import asyncio
import base64
import hashlib
from uuid import uuid4

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.booking.app import create_app
from app.core import crypto
from app.core.database import AsyncSessionLocal, set_tenant_context
from lab002_acceptance import named_bench_processing, seeded_world, PASS, world
from session_helpers import activate_test_factor, issue_test_token

pytestmark = pytest.mark.asyncio


async def issued(w):
    w.clinical005 = True
    w.keys = crypto.generate_x25519_keypair()
    w.source = await named_bench_processing(w,w.keys)
    w.endpoint = w.url+"/corrections/"+w.order
    w.patient = "/api/v1/patients/me/reports"
    w.link = f"/api/v1/patients/reports/{w.source}/encrypted"
    w.proof = f"/api/v1/lab-booking/labs/{w.lab.id}/session/confirm"
    w.before = (await w.api.get(w.link,headers=w.h[0])).json()
    assert w.before["lifecycle"]=="CURRENT"
    assert hashlib.sha256(w.original_pdf).hexdigest()==w.before["content_sha256"]
    return dict(action="REQUEST",request_id=str(uuid4()),source=w.source,source_version=1,
                digest=w.before["content_sha256"],category="CLINICAL",reason="TEST ONLY correction")


async def confirm(w):
    assert (await w.api.post(w.proof,headers=w.h[7],json={"password":PASS})).status_code==200


async def post(w,role,body,expected=200):
    result=await w.api.post(w.endpoint,headers=w.h[role],json=body)
    assert result.status_code==expected,(result.status_code,result.json().get("detail"))
    return result.json()


async def test_amendment(world):
    w=world
    initial=await issued(w)
    queue=w.url+"/corrections"
    listed=await w.api.get(queue,headers=w.h[5])
    assert listed.status_code==200 and listed.json()[0]["source"]==w.source
    assert (await w.api.get(w.endpoint,headers=w.h[0])).status_code==403
    assert (await w.api.get(w.endpoint,headers=w.h[2])).status_code==403
    pending={"Authorization":"Bearer "+await issue_test_token(w.users[5].id)}
    assert (await w.api.get(w.endpoint,headers=pending)).status_code==403
    wrong=w.endpoint.replace(str(w.sites[0].id),str(w.sites[1].id))
    assert (await w.api.get(wrong,headers=w.h[5])).status_code==403
    async with seeded_world() as other:
        assert (await w.api.get(w.endpoint,headers=other.h[5])).status_code==403
    await post(w,2,initial,403)
    await post(w,5,{**initial,"reason":"  "},422)
    await post(w,5,{**initial,"patient":str(w.patients[1].id)},422)
    await post(w,5,{**initial,"source":str(uuid4())},409)
    first=await post(w,5,initial)
    assert first["stage"]=="REQUESTED"
    review=await w.api.get(w.url+"/review-tasks",headers=w.h[7])
    assert review.status_code==200 and any(row["correction_stage"]=="REQUESTED" for row in review.json())
    assert all("results" not in row and "reason" not in row for row in review.json())
    metrics=await w.api.get(w.url+"/operations",headers=w.h[2])
    assert metrics.status_code==200 and metrics.json()["corrections"]==[{"stage":"REQUESTED","total":1}]
    assert (await w.api.get(w.url+"/cases/"+w.order+"/verified-pdf",headers=w.h[7])).status_code==409
    assert first["revision"]==(await post(w,5,initial))["revision"]
    await post(w,5,{**initial,"request_id":str(uuid4())},409)
    def action(n,op,**kw):
        return dict(action=op,request_id=first["request_id"],revision=n,**kw)
    accept=action(1,"ACCEPT",reason="TEST ONLY review")
    await post(w,5,accept,403)
    await post(w,7,accept,403)
    await confirm(w)
    await post(w,7,action(1,"APPROVE",reason="TEST ONLY"),409)
    await post(w,7,action(1,"CLARIFY",reason="TEST ONLY evidence"))
    await post(w,5,action(2,"ANSWER",reason="TEST ONLY answered"))
    await post(w,7,{**accept,"revision":3})
    detail=(await w.api.get(w.endpoint,headers=w.h[5])).json()
    result=detail["results"][0]
    change={"result_id":result["id"],"value":"TEST ONLY corrected","flag":"UNASSESSED"}
    save=action(4,"SAVE",notice="TEST ONLY corrected entry",changes=[change])
    await post(w,5,{**save,"changes":[{**change,"result_id":str(uuid4())}]},422)
    responses=await asyncio.gather(*(w.api.post(w.endpoint,headers=w.h[5],json=save) for _ in range(2)))
    assert sorted(r.status_code for r in responses)==[200,409]
    assert len((await w.api.get(w.patient,headers=w.h[0])).json())==1
    await post(w,5,{**save,"revision":5,"notice":"TEST ONLY updated notice"})
    await post(w,5,action(6,"SUBMIT"))
    approve=action(7,"APPROVE",reason="TEST ONLY reviewed")
    await post(w,5,approve,403)
    with psycopg.connect(w.admin) as seed:
        seed.execute("UPDATE qc_lots SET is_active=false WHERE tenant_id=%s",(w.lab.id,))
    assert "level missing" in (await post(w,7,approve,409))["detail"]
    with psycopg.connect(w.admin) as seed:
        seed.execute("UPDATE qc_lots SET is_active=true WHERE tenant_id=%s",(w.lab.id,))
        seed.execute("UPDATE branch_sandbox.session_confirmations SET confirmed_at=now()-interval '6 minutes' WHERE laboratory_id=%s",(w.lab.id,))
    await post(w,7,approve,403)
    await confirm(w)
    await post(w,7,approve)
    with psycopg.connect(w.admin) as seed:
        seed.execute("UPDATE branch_sandbox.authorization_evidence SET expires_at=now()-interval '1 second' WHERE laboratory_id=%s AND kind='WORKSTATION'",(w.lab.id,))
    await post(w,7,action(8,"PREPARE"),403)
    with psycopg.connect(w.admin) as seed:
        seed.execute("UPDATE branch_sandbox.authorization_evidence SET expires_at=now()+interval '30 minutes' WHERE laboratory_id=%s AND kind='WORKSTATION'",(w.lab.id,))
    prep=await post(w,7,action(8,"PREPARE"))
    pdf=base64.b64decode(prep["pdf"])
    assert pdf.startswith(b"%PDF-") and pdf!=w.original_pdf and hashlib.sha256(pdf).hexdigest()==prep["digest"]
    payload=action(9,"RELEASE",digest=prep["digest"],challenge=prep["challenge"],
                   signature=crypto.sign_report_ed25519(prep["message"].encode(),w.signer))
    await post(w,5,payload,403)
    await post(w,7,{**payload,"challenge":str(uuid4())},409)
    await post(w,7,{**payload,"digest":"0"*64},409)
    for sig in (w.before["signature_ed25519"],base64.b64encode(bytes(64)).decode(),
                crypto.sign_report_ed25519(prep["message"].encode(),crypto.generate_ed25519_keypair()[0])):
        await post(w,7,{**payload,"signature":sig},400)
    # Fail after object insertion. Nothing may leak from the rolled-back publication.
    with psycopg.connect(w.admin) as seed:
        seed.execute("REVOKE INSERT ON report_key_capsules FROM medconnect_app_user")
    try:
        async with AsyncClient(transport=ASGITransport(app=create_app(),raise_app_exceptions=False),base_url="http://testserver") as api:
            assert (await api.post(w.endpoint,json=payload,headers=w.h[7])).status_code==500
        assert len((await w.api.get(w.patient,headers=w.h[0])).json())==1
    finally:
        with psycopg.connect(w.admin) as seed:
            seed.execute("GRANT INSERT ON report_key_capsules TO medconnect_app_user")
    attempts=await asyncio.gather(*(w.api.post(w.endpoint,headers=w.h[7],json=payload) for _ in range(2)))
    assert sorted(r.status_code for r in attempts)==[200,409]
    later=next(r.json()["report_id"] for r in attempts if r.status_code==200)
    await post(w,7,payload,409)
    history=(await w.api.get(w.patient,headers=w.h[0])).json()
    assert {r["version"]:r["lifecycle"] for r in history}=={1:"SUPERSEDED",2:"CURRENT"}
    old=(await w.api.get(w.link,headers=w.h[0])).json()
    assert all(old[k]==w.before[k] for k in ("signature_ed25519","ciphertext","nonce","content_sha256","key_capsule"))
    link=w.link.replace(w.source,later)
    assert (await w.api.get(link,headers=w.h[1])).status_code==404
    second=(await w.api.get(link,headers=w.h[0])).json()
    assert second["nonce"]!=old["nonce"] and second["issuance"]["source"]==w.source
    assert second["metadata_payload"]==prep["message"]
    assert crypto.verify_report_ed25519(second["metadata_payload"].encode(),second["signature_ed25519"],w.public)
    cap=second["key_capsule"]
    key=crypto.unwrap_dek(cap["encrypted_dek"],cap["nonce"],cap["ephemeral_public_key"],w.keys[0])
    assert crypto.decrypt_aes_gcm(second["ciphertext"],second["nonce"],key)==pdf
    await activate_test_factor(w.api,w.h[6],PASS)
    doctor=f"/api/v1/doctors/reports/{later}/capsule"
    center="/api/v1/lab-booking/mobile/inbox"
    doctor_scope={"workspace":"DOCTOR"}
    page=(await w.api.get(center,params=doctor_scope,headers=w.h[6])).json()
    notices={item["kind"]:item["id"] for item in page["items"]}
    assert {"REPORT_CORRECTED","REPORT_RELEASED"}<=set(notices)
    mobile_link=center+"/"+notices["REPORT_CORRECTED"]+"/open"
    assert (await w.api.post(mobile_link,params=doctor_scope,headers=w.h[6])).json()=={"route":"reports"}
    for ix,role in [(5,"TECHNICIAN"),(7,"PATHOLOGIST")]:
        assigned=(await w.api.get(center,params={"workspace":role,"lab":str(w.lab.id),"site":str(w.sites[0].id)},headers=w.h[ix])).json()
        assert any(n["kind"]=="CORRECTION_RELEASED" for n in assigned["items"])
    patient_feed="/api/v1/lab-booking/me/notifications"
    doctor_feed="/api/v1/doctors/notifications"
    updates=(await w.api.get(patient_feed,headers=w.h[0])).json()
    assert any(e["kind"]=="REPORT_CORRECTED" and e["reference"]=="View the updated report securely." for e in updates)
    assert not any(e["kind"]=="REPORT_CORRECTED" for e in (await w.api.get(patient_feed,headers=w.h[1])).json())
    assert any(e["event_type"]=="REPORT_CORRECTED" and not e["details"]
               for e in (await w.api.get(doctor_feed,headers=w.h[6])).json())
    assert (await w.api.get(doctor,headers=w.h[6])).status_code==403
    assert (await w.api.post(f"/api/v1/consent/{w.consent}/revoke",headers=w.h[0])).status_code==200
    assert (await w.api.post(mobile_link,params=doctor_scope,headers=w.h[6])).status_code==404
    assert not any(e["event_type"]=="REPORT_CORRECTED" for e in (await w.api.get(doctor_feed,headers=w.h[6])).json())
    assert (await w.api.get(doctor,headers=w.h[6])).status_code==403
    async with AsyncSessionLocal() as db:
        assert await db.scalar(text("SELECT current_user"))=="medconnect_app_user"
        await set_tenant_context(db,w.lab.id)
        assert await db.scalar(text("SELECT count(*) FROM booking_sandbox.correction_log"))==0
        assert await db.scalar(text("SELECT count(*) FROM booking_sandbox.version_notice"))==1
        await set_tenant_context(db,uuid4())
        assert await db.scalar(text("SELECT count(*) FROM booking_sandbox.version_notice"))==0
    # Actual runtime role must reject tampering, even with the correct tenant.
    for query in ("UPDATE diagnostic_reports SET content_sha256=content_sha256 WHERE id=:id",
                  "DELETE FROM report_key_capsules WHERE report_id=:id AND recipient_type='PATIENT'",
                  "DELETE FROM booking_sandbox.correction_log WHERE source=:id"):
        async with AsyncSessionLocal() as db:
            await set_tenant_context(db,w.lab.id)
            with pytest.raises(DBAPIError) as failure:
                await db.execute(text(query),{"id":w.source})
            assert failure.value.orig.sqlstate=="42501"
            await db.rollback()
    with psycopg.connect(w.admin) as seed:
        assert seed.execute("SELECT COUNT(DISTINCT report) FROM booking_sandbox.quality_decision WHERE lab=%s AND report IS NOT NULL",(w.lab.id,)).fetchone()==(2,)
        assert seed.execute("SELECT count(*) FROM audit_events WHERE laboratory_id=%s AND event_type='CORRECTION_RELEASED'",(w.lab.id,)).fetchone()==(1,)
        seed.execute("UPDATE user_sessions SET is_revoked=true WHERE user_id=%s",(w.users[5].id,))
    assert (await w.api.get(queue,headers=w.h[5])).status_code==401


@pytest.mark.parametrize("category",["WITHDRAWAL","IDENTITY_INCIDENT"])
async def test_recall(world,category):
    w=world
    data={**await issued(w),"category":category}
    print_route=w.url+"/print/request/"+w.order
    document=dict(kind="REPORT",printer="TEST_ONLY_VIRTUAL",reference=str(w.source),
                  copies=1,reprint=False,confirm=True)
    proof=await w.api.post(print_route,headers=w.h[7],json=document)
    assert proof.status_code==201
    pending=w.url+"/print/"+proof.json()["id"]+"/submit"
    await activate_test_factor(w.api,w.h[6],PASS)
    await confirm(w)
    if category=="WITHDRAWAL":
        reject=await post(w,5,{**data,"request_id":str(uuid4())})
        refused=await post(w,7,dict(action="REJECT",request_id=reject["request_id"],revision=1,
                                    reason="TEST ONLY missing justification"))
        assert refused["stage"]=="REJECTED"
        assert (await w.api.get(w.link,headers=w.h[0])).json()["lifecycle"]=="CURRENT"
    first=await post(w,5,data)
    if category=="IDENTITY_INCIDENT":
        assert (await w.api.get(w.link,headers=w.h[0])).status_code==410
        assert (await w.api.post(print_route,headers=w.h[7],json=document)).status_code==409
    await post(w,7,dict(action="ACCEPT",request_id=first["request_id"],revision=1,reason="TEST ONLY accepted"))
    recall=dict(action="WITHDRAW",request_id=first["request_id"],revision=2,reason="TEST ONLY recall")
    await post(w,5,recall,403)
    await post(w,7,{**recall,"reason":""},422)
    assert (await post(w,7,recall))["stage"]=="WITHDRAWN"
    assert (await w.api.post(print_route,headers=w.h[7],json=document)).status_code==409
    assert (await w.api.post(pending,headers=w.h[7])).json()["state"]=="FAILED"
    await post(w,7,recall,409)
    await post(w,5,{**data,"request_id":str(uuid4())},409)
    for route,index,key in (("/api/v1/doctors/notifications",6,"event_type"),
                            ("/api/v1/lab-booking/me/notifications",0,"kind")):
        notices=(await w.api.get(route,headers=w.h[index])).json()
        assert any(e[key]=="REPORT_WITHDRAWN" for e in notices)
        assert any(e[key]=="REPORT_ON_HOLD" for e in notices)==(category=="IDENTITY_INCIDENT")
        workspace="PATIENT" if index==0 else "DOCTOR"
        center="/api/v1/lab-booking/mobile/inbox"
        updates=(await w.api.get(center,headers=w.h[index],params={"workspace":workspace})).json()["items"]
        assert sum(n["kind"]=="REPORT_WITHDRAWN" for n in updates)==1
        assert any(n["kind"]=="REPORT_ON_HOLD" for n in updates)==(category=="IDENTITY_INCIDENT")
        original=next(n for n in updates if n["kind"]=="REPORT_RELEASED")
        dest=await w.api.post(center+"/"+original["id"]+"/open",headers=w.h[index],params={"workspace":workspace})
        assert dest.status_code==200 and dest.json()["route"]=="reports" and "url" not in dest.json()
    for route,index in ((w.patient,0),("/api/v1/doctors/reports",6)):
        assert (await w.api.get(route,headers=w.h[index])).json()[0]["lifecycle"]=="WITHDRAWN"
    assert (await w.api.get(w.link,headers=w.h[0])).status_code==410
    assert (await w.api.get(f"/api/v1/doctors/reports/{w.source}/encrypted",headers=w.h[6])).status_code==410
    with psycopg.connect(w.admin) as seed:
        assert seed.execute("SELECT content_sha256,signature_ed25519 FROM diagnostic_reports WHERE id=%s",(w.source,)).fetchone()==(w.before["content_sha256"],w.before["signature_ed25519"])
