import pytest
from app.core import crypto
from app.services.report_generator import ClinicalReportGenerator


def test_clinical_pdf_generation_and_ed25519_encryption():
    # 1. Generate Pathologist Signing Keypair (Ed25519)
    signing_priv_raw, signing_pub_raw = crypto.generate_ed25519_keypair()

    # 2. Generate Patient Recipient Keypair (X25519)
    patient_priv_raw, patient_pub_raw = crypto.generate_x25519_keypair()

    test_results = [
        {
            "parameter_name": "Hemoglobin",
            "parameter_code": "HGB",
            "raw_value": "14.2",
            "unit": "g/dL",
            "reference_range": "13.0 - 17.0",
            "is_panic_value": False
        },
        {
            "parameter_name": "Platelet Count",
            "parameter_code": "PLT",
            "raw_value": "35",
            "unit": "10^3/uL",
            "reference_range": "150 - 450",
            "is_panic_value": True  # Severe Thrombocytopenia Panic Alert
        }
    ]

    bundle = ClinicalReportGenerator.generate_and_encrypt(
        lab_name="Metro Central Pathology & Diagnostics",
        lab_address="12 MG Road, Bengaluru, Karnataka 560001",
        lab_license="NABL-MED-99214 / ICMR-2026-KA-001",
        report_number="REP-2026-00991",
        patient_mrn="MRN-BLR-88219",
        patient_name="Anita Kumari",
        patient_age="34 Yrs",
        patient_gender="Female",
        referring_doctor="Dr. Suresh V., MD (Med)",
        sample_barcode="BAR-CBC-99120",
        sample_type="Whole Blood (EDTA)",
        collected_at="2026-11-17 09:30 IST",
        reported_at="2026-11-17 11:45 IST",
        test_title="Complete Blood Count (CBC) with Platelets",
        results=test_results,
        pathologist_name="Dr. Arvind Deshmukh",
        pathologist_reg_no="KMC-48192-2012",
        signing_private_raw=signing_priv_raw,
        signing_public_raw=signing_pub_raw,
        patient_x25519_public_raw=patient_pub_raw
    )

    # Assertions
    raw_pdf = bundle["raw_pdf_bytes"]
    assert raw_pdf.startswith(b"%PDF"), "Must generate a valid PDF document with %PDF magic header"
    assert bundle["pdf_size_bytes"] > 1000

    # Verify Ed25519 Digital Signature over canonical results + version + metadata
    report_signing_payload = bundle["signed_payload"].encode("utf-8")
    is_valid_sig = crypto.verify_report_ed25519(
        report_signing_payload,
        bundle["signature_b64"],
        signing_pub_raw
    )
    assert is_valid_sig is True, "Pathologist Ed25519 digital signature must be mathematically valid"

    # Tampering with results must invalidate signature
    tampered_payload = bundle["signed_payload"].replace(bundle["results_sha256"], "0" * 64).encode("utf-8")
    assert crypto.verify_report_ed25519(tampered_payload, bundle["signature_b64"], signing_pub_raw) is False

    # Verify Zero-Knowledge Decapsulation & AES-256-GCM Decryption by Patient
    capsule = bundle["patient_key_capsule"]
    recovered_dek = crypto.unwrap_dek(
        encrypted_dek_b64=capsule["encrypted_dek"],
        nonce_b64=capsule["nonce"],
        ephemeral_public_b64=capsule["ephemeral_public_key"],
        recipient_private_raw=patient_priv_raw
    )

    ciphertext_bundle = bundle["ciphertext_bundle"]
    decrypted_pdf = crypto.decrypt_aes_gcm(
        ciphertext_b64=ciphertext_bundle["ciphertext"],
        nonce_b64=ciphertext_bundle["nonce"],
        key=recovered_dek
    )

    assert decrypted_pdf == raw_pdf, "Patient must recover the exact byte-identical PDF document"
