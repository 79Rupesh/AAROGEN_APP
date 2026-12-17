import uuid
import base64
import hashlib
from sqlalchemy import select
from app.core import crypto
import pytest
from httpx import AsyncClient
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.models.diagnostic import DiagnosticReport, OrderStatus, TestOrder
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from session_helpers import issue_test_token, enroll_doctor_key
from app.core.security import hash_password
from app.core.crypto import generate_ed25519_keypair, sign_report_ed25519


@pytest.mark.asyncio
async def test_full_clinical_laboratory_workflow(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]
    priv_sign, pub_sign = generate_ed25519_keypair()

    # 1. Setup Lab, administrator, receptionist, Pathologist, and Technician.  Test-catalog
    # management is an administrative action; a pathologist must not be granted
    # that capability merely to set up a clinical workflow.
    async with AsyncSessionLocal() as session:
        lab = Laboratory(name="Metropolis Diagnostic Central", code=f"METRO-{uid.upper()}", license_number="LIC-METRO-01", is_active=True)
        session.add(lab)
        await session.flush()

        pathologist = User(email=f"path_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Dr. Mehta (MD Path)", is_active=True)
        technician = User(email=f"tech_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Sanjay (Technician)", is_active=True)
        administrator = User(email=f"admin_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Lab Administrator", is_active=True)
        receptionist = User(email=f"reception_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Receptionist", is_active=True)
        session.add_all([pathologist, technician, administrator, receptionist])
        await session.flush()

        session.add_all([
            LaboratoryMembership(laboratory_id=lab.id, user_id=pathologist.id, role=LaboratoryRole.PATHOLOGIST),
            LaboratoryMembership(laboratory_id=lab.id, user_id=technician.id, role=LaboratoryRole.TECHNICIAN),
            LaboratoryMembership(laboratory_id=lab.id, user_id=administrator.id, role=LaboratoryRole.LAB_ADMIN),
            LaboratoryMembership(laboratory_id=lab.id, user_id=receptionist.id, role=LaboratoryRole.RECEPTIONIST),
        ])
        await session.commit()
        lab_id = str(lab.id)
        path_id = str(pathologist.id)
        tech_id = str(technician.id)
        admin_id = str(administrator.id)
        reception_id = str(receptionist.id)

    path_token = await issue_test_token(subject=path_id, claims={"laboratory_id": lab_id})
    tech_token = await issue_test_token(subject=tech_id, claims={"laboratory_id": lab_id})
    admin_token = await issue_test_token(subject=admin_id, claims={"laboratory_id": lab_id})
    reception_token = await issue_test_token(subject=reception_id, claims={"laboratory_id": lab_id})
    path_headers = {"Authorization": f"Bearer {path_token}"}
    tech_headers = {"Authorization": f"Bearer {tech_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    reception_headers = {"Authorization": f"Bearer {reception_token}"}

    # 2. Add Test to Catalog (e.g. Hemoglobin / CBC)
    cat_payload = {
        "code": "HGB",
        "name": "Hemoglobin",
        "department": "Hematology",
        "specimen_type": "EDTA Whole Blood",
        "reference_ranges": {"low": 12.0, "high": 17.5, "panic_low": 6.0, "panic_high": 20.0, "unit": "g/dL"},
        "price": 250.00
    }
    cat_res = await client.post(f"/api/v1/laboratories/{lab_id}/catalog", headers=admin_headers, json=cat_payload)
    assert cat_res.status_code == 201, cat_res.text

    enrollment = f"enroll:{path_id}:{lab_id}:{pub_sign.hex()}".encode()
    enrolled = await client.post(f"/api/v1/laboratories/{lab_id}/signing-keys/enroll", headers=admin_headers, json={
        "pathologist_user_id": path_id, "public_key_hex": pub_sign.hex(),
        "proof_of_possession_b64": sign_report_ed25519(enrollment, priv_sign),
    })
    assert enrolled.status_code == 201
    account = {"email": f"patient-{uid}@example.in", "password": "PatientPassword123", "full_name": "Aarav Sharma"}
    assert (await client.post("/api/v1/auth/register", json=account)).status_code == 201
    login = await client.post("/api/v1/auth/login", json=account)
    patient_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    card = await client.get("/api/v1/patients/card", headers=patient_headers)
    patient_private, patient_public = crypto.generate_x25519_keypair()
    patient_key = base64.b64encode(patient_public).decode()
    assert (await client.put("/api/v1/patients/me/public-key", headers=patient_headers,
                             json={"public_key": patient_key})).status_code == 200

    # 3. Register Patient (Encrypted Demographics)
    pat_payload = {
        "permanent_patient_id": card.json()["permanent_patient_id"],
        "full_name": "Aarav Sharma",
        "phone_number": "+91 98111 22334",
        "birth_year": 1988,
        "gender": "MALE",
        "blood_group": "O+"
    }
    pat_res = await client.post(f"/api/v1/laboratories/{lab_id}/patients", headers=reception_headers, json=pat_payload)
    assert pat_res.status_code == 201, pat_res.text
    patient = pat_res.json()
    assert patient["lab_mrn"].startswith("MRN-")
    assert "Aarav Sharma" not in patient["full_name_encrypted"]  # Encrypted!
    assert patient["blood_group"] == "O+"
    repeat = await client.post(f"/api/v1/laboratories/{lab_id}/patients", headers=reception_headers, json=pat_payload)
    assert repeat.json()["id"] == patient["id"]

    # 4. Book online as the patient and verify the persisted order and price.
    order_res = await client.post(f"/api/v1/patients/me/booking/{lab_id}", headers=patient_headers,
                                  json={"request_id": str(uuid.uuid4()), "test_codes": ["HGB"]})
    assert order_res.status_code == 200, order_res.text
    order_number = order_res.json()["order_number"]
    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, lab.id)
        saved_order = await db.scalar(select(TestOrder).where(TestOrder.order_number == order_number))
        assert str(saved_order.lab_patient_record_id) == patient["id"]
        assert saved_order.status == OrderStatus.PENDING
        order = {"id": str(saved_order.id), "order_number": order_number}
    billing=f"/api/v1/laboratories/{lab_id}/billing/invoices"
    invoice=(await client.post(billing,headers=reception_headers,json={"order_id":order["id"]})).json()["id"]
    receipt=await client.post(f"{billing}/{invoice}/payments",headers=reception_headers,json={"amount":"250.00","mode":"CASH","request_id":str(uuid.uuid4())})
    assert receipt.status_code==200
    assert float((await client.get("/api/v1/patients/me/bills",headers=patient_headers)).json()[0]["due"])==0
    tracking = await client.get(f"/api/v1/laboratories/{lab_id}/samples", headers=reception_headers)
    sample_barcode = tracking.json()["items"][0]["barcode"]
    assert tracking.json()["items"][0]["order_number"] == order_number
    summary = await client.get(f"/api/v1/laboratories/{lab_id}/dashboard-summary", headers=reception_headers)
    assert summary.json() == {"patients": 1, "catalog": 1}
    assert (await client.get(f"/api/v1/laboratories/{lab_id}/dashboard-summary", headers=patient_headers)).status_code == 403
    assert "clinical_value" not in tracking.json()["items"][0]
    assert (await client.get(f"/api/v1/laboratories/{lab_id}/worklist", headers=reception_headers)).status_code == 403

    # 5. Collect Sample (Phlebotomy / Accessioning)
    collect_res = await client.post(f"/api/v1/laboratories/{lab_id}/samples/{sample_barcode}/collect", headers=reception_headers)
    assert collect_res.status_code == 200, collect_res.text
    assert collect_res.json()["status"] == "COLLECTED"
    reject_url = f"/api/v1/laboratories/{lab_id}/samples/{sample_barcode}/reject"
    assert (await client.post(reject_url,headers=reception_headers,json={"reason":"Sample unsuitable"})).status_code==403
    replacement=await client.post(reject_url,headers=tech_headers,json={"reason":"Sample unsuitable"})
    assert replacement.status_code==200,replacement.text
    assert (await client.post(reject_url,headers=tech_headers,json={"reason":"Sample unsuitable"})).status_code==409
    sample_barcode=replacement.json()["barcode"]
    assert (await client.post(f"/api/v1/laboratories/{lab_id}/samples/{sample_barcode}/collect",headers=reception_headers)).status_code==200

    # 6. Ingest Raw Machine Result from Analyzer (Must be RAW_MACHINE_UNVERIFIED)
    ingest_payload = {
        "barcode": sample_barcode,
        "parameter_code": "HGB",
        "parameter_name": "Hemoglobin",
        "raw_value": "24.8",
        "numeric_value": 24.8,
        "unit": "g/dL",
        "analyzer_serial": "Sysmex-XN-1000"
    }
    ingest_res = await client.post(f"/api/v1/laboratories/{lab_id}/results/ingest", headers=tech_headers, json=ingest_payload)
    assert ingest_res.status_code == 200, ingest_res.text
    result_data = ingest_res.json()
    assert result_data["status"] == "RAW_MACHINE_UNVERIFIED"
    result_id = result_data["id"]

    feed=f"/api/v1/laboratories/{lab_id}/critical-alerts"
    assert (await client.get(feed,headers=reception_headers)).status_code==403
    alerts=(await client.get(feed,headers=tech_headers)).json()
    assert len(alerts)==1 and not alerts[0]["acknowledged"]
    assert (await client.post(feed+"/"+alerts[0]["id"]+"/acknowledge",headers=path_headers)).status_code==200
    assert (await client.get(feed,headers=tech_headers)).json()[0]["acknowledged"]
    entry_url=f"/api/v1/laboratories/{lab_id}/orders/{order['id']}/entry"
    sheet=await client.get(entry_url,headers=tech_headers)
    assert sheet.status_code==200,sheet.text
    assert sheet.json()["items"][0]["value"]=="24.8" and sheet.json()["bill_date"]
    assert (await client.get(entry_url,headers=reception_headers)).status_code==403
    draft_url=f"/api/v1/laboratories/{lab_id}/results/{result_id}/clear-draft"
    assert (await client.post(draft_url,headers=tech_headers,json={"reason":"Recheck result entry"})).status_code==200
    assert (await client.get(entry_url,headers=tech_headers)).json()["items"][0]["value"]=="PENDING"
    assert (await client.post(f"/api/v1/laboratories/{lab_id}/results/ingest",headers=tech_headers,json=ingest_payload)).status_code==200
    # 7. Pathologist tries to sign report before verification (Should be REJECTED!)
    pdf = b"%PDF-1.4 test document"
    digest = hashlib.sha256(pdf).hexdigest()
    signed = f"aarogen-report:v1:{lab_id}:{order['id']}:{patient_key}:{digest}".encode()
    raw_sig = sign_report_ed25519(signed, priv_sign)
    dek = crypto.generate_symmetric_dek()
    sign_payload = {"order_id": order["id"], "report_pdf_hash": digest, "signature_ed25519": raw_sig,
                    "recipient_public_key": patient_key, "key_capsule": crypto.wrap_dek_for_recipient(dek, patient_public),
                    **crypto.encrypt_aes_gcm(pdf, dek)}
    early_sign_res = await client.post(f"/api/v1/laboratories/{lab_id}/reports/sign", headers=path_headers, json=sign_payload)
    assert early_sign_res.status_code == 400
    assert "still unverified" in early_sign_res.json()["detail"]

    # 8. Technician Bench Review
    rev_res = await client.post(f"/api/v1/laboratories/{lab_id}/results/review", headers=tech_headers, json={"result_ids": [result_id]})
    assert rev_res.status_code == 200

    # 9. Pathologist Verification
    ver_res = await client.post(f"/api/v1/laboratories/{lab_id}/results/verify", headers=path_headers, json={"result_ids": [result_id]})
    assert ver_res.status_code == 200

    assert (await client.post(draft_url,headers=tech_headers,json={"reason":"Recheck result entry"})).status_code==409
    # 10. Pathologist Digital Report Signing (Now it MUST succeed!)
    rendered_pdf = await client.get(f"/api/v1/laboratories/{lab_id}/orders/{order['id']}/verified-pdf",headers=path_headers)
    assert rendered_pdf.status_code==200 and rendered_pdf.content.startswith(b"%PDF-")
    pdf=rendered_pdf.content
    digest=hashlib.sha256(pdf).hexdigest()
    raw_sig=sign_report_ed25519(f"aarogen-report:v1:{lab_id}:{order['id']}:{patient_key}:{digest}".encode(),priv_sign)
    sign_payload.update(report_pdf_hash=digest,signature_ed25519=raw_sig,**crypto.encrypt_aes_gcm(pdf,dek))
    final_sign_res = await client.post(f"/api/v1/laboratories/{lab_id}/reports/sign", headers=path_headers, json=sign_payload)
    assert final_sign_res.status_code == 201, final_sign_res.text
    report = final_sign_res.json()
    assert report["status"] == "FINAL"
    assert report["signature_ed25519"] == raw_sig
    bundle = (await client.get(f"/api/v1/patients/reports/{report['id']}/encrypted", headers=patient_headers)).json()
    capsule = bundle["key_capsule"]
    recovered = crypto.unwrap_dek(capsule["encrypted_dek"], capsule["nonce"], capsule["ephemeral_public_key"], patient_private)
    assert crypto.decrypt_aes_gcm(bundle["ciphertext"], bundle["nonce"], recovered) == pdf
    assert crypto.verify_report_ed25519(bundle["metadata_payload"].encode(), bundle["signature_ed25519"], pub_sign)

    reason = "Corrected transcription"
    changed_pdf = b"%PDF-1.4 amended document"
    digest2 = hashlib.sha256(changed_pdf).hexdigest()
    signed2 = f"aarogen-report:v1:{lab_id}:{order['id']}:{patient_key}:{digest2}:amends:{report['id']}:{hashlib.sha256(reason.encode()).hexdigest()}"
    amended = {**sign_payload, **crypto.encrypt_aes_gcm(changed_pdf,dek), "supersedes":report["id"],"amendment_reason":reason,
               "report_pdf_hash":digest2, "signature_ed25519":sign_report_ed25519(signed2.encode(),priv_sign)}
    endpoint=f"/api/v1/laboratories/{lab_id}/reports/sign"
    response=await client.post(endpoint,json=amended,headers=path_headers)
    assert response.status_code==201,response.text
    assert response.json()["version"]==2 and response.json()["status"]=="AMENDED"
    assert (await client.post(endpoint,json=amended,headers=path_headers)).status_code==409
    reports=await client.get(f"/api/v1/laboratories/{lab_id}/released-reports",params={"q":order["order_number"]},headers=path_headers)
    assert [r["version"] for r in reports.json()]==[2,1]


    async with AsyncSessionLocal() as session:
        doctor=User(email=f"review-{uid}@example.in",full_name="Reviewing doctor",is_doctor=True,is_doctor_verified=True,password_hash=hash_password("TEST-ONLY-Doctor!23"))
        session.add(doctor)
        await session.commit()
    doc_id=str(doctor.id)
    doc_h={"Authorization":f"Bearer {await issue_test_token(doc_id)}"}
    from session_helpers import activate_test_factor
    await activate_test_factor(client, doc_h, "TEST-ONLY-Doctor!23")
    private,public=crypto.generate_x25519_keypair()
    key=(await enroll_doctor_key(client,doc_h,doc_id,private,public)).json()
    incomplete_consent = await client.post("/api/v1/doctors/consent-requests", headers=doc_h, json={
        "permanent_patient_id": card.json()["permanent_patient_id"], "disclosing_laboratory_id": lab_id,
        "scope": "SINGLE_ORDER", "purpose": "Review diagnostic results", "duration_hours": 24,
    })
    assert incomplete_consent.status_code == 422
    consent=await client.post("/api/v1/doctors/consent-requests",headers=doc_h,json={
        "permanent_patient_id":card.json()["permanent_patient_id"],"disclosing_laboratory_id":lab_id,"order_id":order["id"],
        "scope":"SINGLE_ORDER","purpose":"Review diagnostic results","duration_hours":24})
    assert consent.status_code==201,consent.text
    grant=consent.json()["id"]
    prefix=f"/api/v1/consent/{grant}"
    assert (await client.post(prefix+"/approve",headers=patient_headers)).status_code==200
    context=crypto.build_doctor_capsule_aad(consent_id=grant,global_patient_id=patient["global_patient_id"],doctor_user_id=doc_id,
            report_id=report["id"],doctor_key_version=key["key_version"],doctor_key_fingerprint=key["key_fingerprint"])
    wrapped=crypto.wrap_dek_for_recipient(recovered,public,aad=context.encode())
    upload=await client.post(prefix+"/capsules",headers=patient_headers,json={"capsules":[{**wrapped,"aad_context":context,
        "report_id":report["id"],"doctor_key_id":key["id"],"doctor_key_version":key["key_version"]}]})
    assert upload.status_code==200,upload.text
    endpoint=f"/api/v1/doctors/reports/{report['id']}/capsule"
    shared=(await client.get(endpoint,headers=doc_h)).json()
    capsule=shared["re_encrypted_key_capsule"]
    doc_dek=crypto.unwrap_dek(capsule["encrypted_dek"],capsule["nonce"],capsule["ephemeral_public_key"],private,aad=context.encode())
    assert crypto.decrypt_aes_gcm(shared["ciphertext"],shared["nonce"],doc_dek)==pdf
    assert (await client.post(prefix+"/revoke",headers=patient_headers)).status_code==200
    assert (await client.get(endpoint,headers=doc_h)).status_code==403
    notices = (await client.get("/api/v1/doctors/notifications", headers=doc_h)).json()
    assert any(item["event_type"] == "CONSENT_GRANT_REVOKED" and item["details"]["consent_id"] == grant for item in notices)
    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, lab.id)
        stored_report = await db.get(DiagnosticReport, uuid.UUID(report["id"]))
        assert stored_report.version == 1 and stored_report.content_sha256 == hashlib.sha256(pdf).hexdigest()
