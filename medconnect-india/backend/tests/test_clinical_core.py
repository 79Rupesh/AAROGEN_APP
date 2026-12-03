import uuid
import pytest
from httpx import AsyncClient
from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.core.security import hash_password, create_access_token
from app.core.crypto import generate_ed25519_keypair, sign_report_ed25519


@pytest.mark.asyncio
async def test_full_clinical_laboratory_workflow(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]
    priv_sign, pub_sign = generate_ed25519_keypair()

    # 1. Setup Lab, Pathologist, Technician
    async with AsyncSessionLocal() as session:
        lab = Laboratory(name="Metropolis Diagnostic Central", code=f"METRO-{uid.upper()}", license_number="LIC-METRO-01", is_active=True)
        session.add(lab)
        await session.flush()

        pathologist = User(email=f"path_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Dr. Mehta (MD Path)", is_active=True)
        technician = User(email=f"tech_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Sanjay (Technician)", is_active=True)
        session.add_all([pathologist, technician])
        await session.flush()

        session.add_all([
            LaboratoryMembership(laboratory_id=lab.id, user_id=pathologist.id, role=LaboratoryRole.PATHOLOGIST),
            LaboratoryMembership(laboratory_id=lab.id, user_id=technician.id, role=LaboratoryRole.TECHNICIAN),
        ])
        await session.commit()
        lab_id = str(lab.id)
        path_id = str(pathologist.id)
        tech_id = str(technician.id)

    path_token = create_access_token(subject=path_id, claims={"laboratory_id": lab_id})
    tech_token = create_access_token(subject=tech_id, claims={"laboratory_id": lab_id})
    path_headers = {"Authorization": f"Bearer {path_token}"}
    tech_headers = {"Authorization": f"Bearer {tech_token}"}

    # 2. Add Test to Catalog (e.g. Hemoglobin / CBC)
    cat_payload = {
        "code": "HGB",
        "name": "Hemoglobin",
        "department": "Hematology",
        "specimen_type": "EDTA Whole Blood",
        "reference_ranges": {"low": 12.0, "high": 17.5, "panic_low": 6.0, "panic_high": 20.0, "unit": "g/dL"},
        "price": 250.00
    }
    cat_res = await client.post(f"/api/v1/laboratories/{lab_id}/catalog", headers=path_headers, json=cat_payload)
    assert cat_res.status_code == 201, cat_res.text

    # 3. Register Patient (Encrypted Demographics)
    pat_payload = {
        "full_name": "Aarav Sharma",
        "phone_number": "+91 98111 22334",
        "birth_year": 1988,
        "gender": "MALE",
        "blood_group": "O+"
    }
    pat_res = await client.post(f"/api/v1/laboratories/{lab_id}/patients", headers=tech_headers, json=pat_payload)
    assert pat_res.status_code == 201, pat_res.text
    patient = pat_res.json()
    assert patient["lab_mrn"].startswith("MRN-")
    assert "Aarav Sharma" not in patient["full_name_encrypted"]  # Encrypted!
    assert patient["blood_group"] == "O+"

    # 4. Place Diagnostic Order
    order_payload = {
        "lab_patient_record_id": patient["id"],
        "test_codes": ["HGB"],
        "referring_doctor": "Dr. V. Rao"
    }
    order_res = await client.post(f"/api/v1/laboratories/{lab_id}/orders", headers=tech_headers, json=order_payload)
    assert order_res.status_code == 201, order_res.text
    order = order_res.json()
    assert len(order["samples"]) == 1
    sample_barcode = order["samples"][0]["barcode"]

    # 5. Collect Sample (Phlebotomy / Accessioning)
    collect_res = await client.post(f"/api/v1/laboratories/{lab_id}/samples/{sample_barcode}/collect", headers=tech_headers)
    assert collect_res.status_code == 200, collect_res.text
    assert collect_res.json()["status"] == "COLLECTED"

    # 6. Ingest Raw Machine Result from Analyzer (Must be RAW_MACHINE_UNVERIFIED)
    ingest_payload = {
        "barcode": sample_barcode,
        "parameter_code": "HGB",
        "parameter_name": "Hemoglobin",
        "raw_value": "14.8",
        "numeric_value": 14.8,
        "unit": "g/dL",
        "analyzer_serial": "Sysmex-XN-1000"
    }
    ingest_res = await client.post(f"/api/v1/laboratories/{lab_id}/results/ingest", headers=tech_headers, json=ingest_payload)
    assert ingest_res.status_code == 200, ingest_res.text
    result_data = ingest_res.json()
    assert result_data["status"] == "RAW_MACHINE_UNVERIFIED"
    result_id = result_data["id"]

    # 7. Pathologist tries to sign report before verification (Should be REJECTED!)
    raw_hash = b"mock_pdf_hash_123456789012345678"
    raw_sig = sign_report_ed25519(raw_hash, priv_sign)
    sign_payload = {
        "order_id": order["id"],
        "report_pdf_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "signature_ed25519": raw_sig,
        "encrypted_s3_key": "reports/2026/ORD-001.pdf.enc"
    }
    early_sign_res = await client.post(f"/api/v1/laboratories/{lab_id}/reports/sign", headers=path_headers, json=sign_payload)
    assert early_sign_res.status_code == 400
    assert "still unverified" in early_sign_res.json()["detail"]

    # 8. Technician Bench Review
    rev_res = await client.post(f"/api/v1/laboratories/{lab_id}/results/review", headers=tech_headers, json={"result_ids": [result_id]})
    assert rev_res.status_code == 200

    # 9. Pathologist Verification
    ver_res = await client.post(f"/api/v1/laboratories/{lab_id}/results/verify", headers=path_headers, json={"result_ids": [result_id]})
    assert ver_res.status_code == 200

    # 10. Pathologist Digital Report Signing (Now it MUST succeed!)
    final_sign_res = await client.post(f"/api/v1/laboratories/{lab_id}/reports/sign", headers=path_headers, json=sign_payload)
    assert final_sign_res.status_code == 201, final_sign_res.text
    report = final_sign_res.json()
    assert report["status"] == "FINAL"
    assert report["signature_ed25519"] == raw_sig
