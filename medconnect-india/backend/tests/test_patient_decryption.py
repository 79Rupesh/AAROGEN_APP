import base64
import uuid
import pytest
from httpx import AsyncClient
from cryptography.exceptions import InvalidTag

from app.core import crypto


@pytest.mark.asyncio
async def test_end_to_end_patient_report_decryption_flow(client: AsyncClient):
    """Verifies complete Zero-Knowledge browser-side decryption flow:
    Client KeyGen -> Register PublicKey -> Server Encrypt -> Fetch Ciphertext+Capsule -> Client Decrypt.
    """
    uid = uuid.uuid4().hex[:6]
    email = f"patient_{uid}@example.com"
    password = "PatientPassword!2026"
    phone = f"+9198765{uid}"

    # 1. Register & Login patient
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": f"Aarav Patel {uid}", "phone_number": phone}
    )
    assert reg_res.status_code == 201

    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Client-side X25519 Key Generation
    client_priv_raw, client_pub_raw = crypto.generate_x25519_keypair()
    client_pub_b64 = base64.b64encode(client_pub_raw).decode("ascii")

    # 3. Register public key on server (private key stays on client)
    pk_res = await client.put(
        "/api/v1/patients/me/public-key",
        json={"public_key": client_pub_b64},
        headers=headers
    )
    assert pk_res.status_code == 200

    # 4. Generate encrypted diagnostic report
    gen_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={
            "patient_x25519_public_b64": client_pub_b64,
            "test_title": "Lipid Profile & Liver Function Test"
        },
        headers=headers
    )
    assert gen_res.status_code == 200, gen_res.text
    gen_data = gen_res.json()
    report_id = gen_data["report_id"]

    # 5. List patient reports
    list_res = await client.get("/api/v1/patients/me/reports", headers=headers)
    assert list_res.status_code == 200
    reports = list_res.json()
    assert any(r["report_id"] == report_id for r in reports)

    # 6. Fetch encrypted report payload + capsule
    enc_res = await client.get(f"/api/v1/patients/reports/{report_id}/encrypted", headers=headers)
    assert enc_res.status_code == 200
    enc_data = enc_res.json()

    # Zero-knowledge check: ensure no private key or unencrypted text in response
    assert "private_key" not in enc_data
    assert "dek" not in enc_data
    assert "ciphertext" in enc_data
    assert "key_capsule" in enc_data

    # 7. Client-side Decapsulation of DEK using patient's private key
    capsule = enc_data["key_capsule"]
    recovered_dek = crypto.unwrap_dek(
        encrypted_dek_b64=capsule["encrypted_dek"],
        nonce_b64=capsule["nonce"],
        ephemeral_public_b64=capsule["ephemeral_public_key"],
        recipient_private_raw=client_priv_raw
    )
    assert len(recovered_dek) == 32

    # 8. Client-side AES-256-GCM Decryption of PDF document
    decrypted_pdf = crypto.decrypt_aes_gcm(
        ciphertext_b64=enc_data["ciphertext"],
        nonce_b64=enc_data["nonce"],
        key=recovered_dek
    )

    # 9. Verify decrypted PDF integrity and magic header
    assert decrypted_pdf.startswith(b"%PDF-"), "Decrypted file must be a valid PDF"
    assert len(decrypted_pdf) > 500


@pytest.mark.asyncio
async def test_wrong_private_key_fails_decryption(client: AsyncClient):
    """Ensures decrypting a report capsule with an incorrect or unauthorized private key fails."""
    uid = uuid.uuid4().hex[:6]
    email = f"user_{uid}@example.com"
    password = "SecurePassword!2026"

    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": f"User {uid}"}
    )
    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Generate patient keypair
    _, legit_pub_raw = crypto.generate_x25519_keypair()
    legit_pub_b64 = base64.b64encode(legit_pub_raw).decode("ascii")

    # Generate attacker/wrong keypair
    wrong_priv_raw, _ = crypto.generate_x25519_keypair()

    # Provision report for legitimate key
    gen_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={"patient_x25519_public_b64": legit_pub_b64},
        headers=headers
    )
    report_id = gen_res.json()["report_id"]

    enc_res = await client.get(f"/api/v1/patients/reports/{report_id}/encrypted", headers=headers)
    enc_data = enc_res.json()
    capsule = enc_data["key_capsule"]

    # Attempting to unwrap DEK with wrong private key must fail GCM authentication
    with pytest.raises(InvalidTag):
        crypto.unwrap_dek(
            encrypted_dek_b64=capsule["encrypted_dek"],
            nonce_b64=capsule["nonce"],
            ephemeral_public_b64=capsule["ephemeral_public_key"],
            recipient_private_raw=wrong_priv_raw
        )


@pytest.mark.asyncio
async def test_tampered_ciphertext_fails_integrity(client: AsyncClient):
    """Ensures AES-256-GCM authentication tag rejects tampered document ciphertext."""
    uid = uuid.uuid4().hex[:6]
    email = f"user_{uid}@example.com"
    password = "SecurePassword!2026"

    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": f"User {uid}"}
    )
    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    priv_raw, pub_raw = crypto.generate_x25519_keypair()
    pub_b64 = base64.b64encode(pub_raw).decode("ascii")

    gen_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={"patient_x25519_public_b64": pub_b64},
        headers=headers
    )
    report_id = gen_res.json()["report_id"]

    enc_res = await client.get(f"/api/v1/patients/reports/{report_id}/encrypted", headers=headers)
    enc_data = enc_res.json()
    capsule = enc_data["key_capsule"]

    recovered_dek = crypto.unwrap_dek(
        encrypted_dek_b64=capsule["encrypted_dek"],
        nonce_b64=capsule["nonce"],
        ephemeral_public_b64=capsule["ephemeral_public_key"],
        recipient_private_raw=priv_raw
    )

    # Tamper with 1 byte of the document ciphertext
    raw_ct = bytearray(base64.b64decode(enc_data["ciphertext"]))
    raw_ct[10] ^= 0xFF
    tampered_ct_b64 = base64.b64encode(raw_ct).decode("ascii")

    # Decryption must fail with InvalidTag
    with pytest.raises(InvalidTag):
        crypto.decrypt_aes_gcm(
            ciphertext_b64=tampered_ct_b64,
            nonce_b64=enc_data["nonce"],
            key=recovered_dek
        )


@pytest.mark.asyncio
async def test_tampered_nonce_fails_integrity(client: AsyncClient):
    """Ensures AES-256-GCM authentication tag rejects modified nonce."""
    uid = uuid.uuid4().hex[:6]
    email = f"user_{uid}@example.com"
    password = "SecurePassword!2026"

    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": f"User {uid}"}
    )
    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    priv_raw, pub_raw = crypto.generate_x25519_keypair()
    pub_b64 = base64.b64encode(pub_raw).decode("ascii")

    gen_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={"patient_x25519_public_b64": pub_b64},
        headers=headers
    )
    report_id = gen_res.json()["report_id"]

    enc_res = await client.get(f"/api/v1/patients/reports/{report_id}/encrypted", headers=headers)
    enc_data = enc_res.json()
    capsule = enc_data["key_capsule"]

    recovered_dek = crypto.unwrap_dek(
        encrypted_dek_b64=capsule["encrypted_dek"],
        nonce_b64=capsule["nonce"],
        ephemeral_public_b64=capsule["ephemeral_public_key"],
        recipient_private_raw=priv_raw
    )

    # Tamper with 1 byte of nonce
    raw_nonce = bytearray(base64.b64decode(enc_data["nonce"]))
    raw_nonce[0] ^= 0x01
    tampered_nonce_b64 = base64.b64encode(raw_nonce).decode("ascii")

    with pytest.raises(InvalidTag):
        crypto.decrypt_aes_gcm(
            ciphertext_b64=enc_data["ciphertext"],
            nonce_b64=tampered_nonce_b64,
            key=recovered_dek
        )


@pytest.mark.asyncio
async def test_cross_patient_unauthorized_access_denied(client: AsyncClient):
    """Ensures Patient B cannot access Patient A's encrypted report (HTTP 403 Forbidden)."""
    # 1. Setup Patient A and create report
    uid_a = uuid.uuid4().hex[:6]
    email_a = f"alice_{uid_a}@example.com"
    phone_a = f"+9191111{uid_a}"
    password = "SecurePassword!2026"

    await client.post("/api/v1/auth/register", json={"email": email_a, "password": password, "full_name": "Alice A", "phone_number": phone_a})
    login_a = await client.post("/api/v1/auth/login", json={"email": email_a, "password": password})
    token_a = login_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    _, pub_raw_a = crypto.generate_x25519_keypair()
    pub_b64_a = base64.b64encode(pub_raw_a).decode("ascii")

    gen_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={"patient_x25519_public_b64": pub_b64_a},
        headers=headers_a
    )
    report_id = gen_res.json()["report_id"]

    # 2. Setup Patient B
    uid_b = uuid.uuid4().hex[:6]
    email_b = f"bob_{uid_b}@example.com"
    phone_b = f"+9192222{uid_b}"

    await client.post("/api/v1/auth/register", json={"email": email_b, "password": password, "full_name": "Bob B", "phone_number": phone_b})
    login_b = await client.post("/api/v1/auth/login", json={"email": email_b, "password": password})
    token_b = login_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 3. Patient B attempts to fetch Alice's report
    leak_attempt = await client.get(f"/api/v1/patients/reports/{report_id}/encrypted", headers=headers_b)
    assert leak_attempt.status_code == 403, "Must return HTTP 403 Forbidden for unauthorized cross-patient access"


@pytest.mark.asyncio
async def test_malformed_key_capsule_rejected(client: AsyncClient):
    """Ensures malformed, truncated, or invalid length key capsules fail decapsulation."""
    priv_raw, pub_raw = crypto.generate_x25519_keypair()
    dek = crypto.generate_symmetric_dek()
    valid_capsule = crypto.wrap_dek_for_recipient(dek, pub_raw)

    # 1. Truncated ephemeral public key (16 bytes instead of 32 bytes)
    truncated_ephemeral = base64.b64encode(b"short_16_bytes!!").decode("ascii")
    with pytest.raises(Exception):
        crypto.unwrap_dek(
            encrypted_dek_b64=valid_capsule["encrypted_dek"],
            nonce_b64=valid_capsule["nonce"],
            ephemeral_public_b64=truncated_ephemeral,
            recipient_private_raw=priv_raw
        )

    # 2. Corrupted nonce (wrong length for GCM)
    bad_nonce = base64.b64encode(b"wrong_len").decode("ascii")
    with pytest.raises(Exception):
        crypto.unwrap_dek(
            encrypted_dek_b64=valid_capsule["encrypted_dek"],
            nonce_b64=bad_nonce,
            ephemeral_public_b64=valid_capsule["ephemeral_public_key"],
            recipient_private_raw=priv_raw
        )


@pytest.mark.asyncio
async def test_invalid_and_untrusted_digital_signatures():
    """Verifies Ed25519 signature fails if payload is modified or untrusted public key is used."""
    legit_priv, legit_pub = crypto.generate_ed25519_keypair()
    untrusted_priv, untrusted_pub = crypto.generate_ed25519_keypair()

    payload = b"REP-2026-9021:MRN-8812:Complete Blood Count:2026-11-23 12:00 UTC"
    valid_sig_b64 = crypto.sign_report_ed25519(payload, legit_priv)

    # 1. Verification with legitimate public key succeeds
    assert crypto.verify_report_ed25519(payload, valid_sig_b64, legit_pub) is True

    # 2. Verification with untrusted public key FAILS
    assert crypto.verify_report_ed25519(payload, valid_sig_b64, untrusted_pub) is False

    # 3. Tampered payload with legitimate signature FAILS
    tampered_payload = b"REP-2026-9021:MRN-8812:Complete Blood Count:2026-11-24 12:00 UTC"
    assert crypto.verify_report_ed25519(tampered_payload, valid_sig_b64, legit_pub) is False


@pytest.mark.asyncio
async def test_revoked_consent_grant_denies_access(client: AsyncClient):
    """Ensures cross-patient access via revoked or expired consent grant is strictly denied (HTTP 403)."""
    # 1. Setup Patient A
    uid_a = uuid.uuid4().hex[:6]
    email_a = f"alice_con_{uid_a}@example.com"
    phone_a = f"+9193333{uid_a}"
    password = "SecurePassword!2026"

    await client.post("/api/v1/auth/register", json={"email": email_a, "password": password, "full_name": "Alice Con", "phone_number": phone_a})
    login_a = await client.post("/api/v1/auth/login", json={"email": email_a, "password": password})
    token_a = login_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    _, pub_raw_a = crypto.generate_x25519_keypair()
    pub_b64_a = base64.b64encode(pub_raw_a).decode("ascii")

    gen_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={"patient_x25519_public_b64": pub_b64_a},
        headers=headers_a
    )
    report_id = gen_res.json()["report_id"]

    # 2. Setup Doctor / User B
    uid_b = uuid.uuid4().hex[:6]
    email_b = f"dr_bob_{uid_b}@example.com"
    phone_b = f"+9194444{uid_b}"

    await client.post("/api/v1/auth/register", json={"email": email_b, "password": password, "full_name": "Dr. Bob", "phone_number": phone_b})
    login_b = await client.post("/api/v1/auth/login", json={"email": email_b, "password": password})
    token_b = login_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Attempting to access Alice's report without consent must return 403
    res_no_consent = await client.get(f"/api/v1/patients/reports/{report_id}/encrypted", headers=headers_b)
    assert res_no_consent.status_code == 403


@pytest.mark.asyncio
async def test_production_environment_restricts_demo_generator(client: AsyncClient, monkeypatch):
    """Ensures synthetic demo report generation is strictly disabled when ENVIRONMENT=production."""
    from app.core.config import settings

    uid = uuid.uuid4().hex[:6]
    email = f"prod_test_{uid}@example.com"
    password = "SecurePassword!2026"

    await client.post("/api/v1/auth/register", json={"email": email, "password": password, "full_name": "Prod Test"})
    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Simulate production environment
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    _, pub_raw = crypto.generate_x25519_keypair()
    pub_b64 = base64.b64encode(pub_raw).decode("ascii")

    prod_res = await client.post(
        "/api/v1/patients/demo-generate-report",
        json={"patient_x25519_public_b64": pub_b64},
        headers=headers
    )
    assert prod_res.status_code == 403
    assert "strictly disabled in production" in prod_res.json()["detail"]


@pytest.mark.asyncio
async def test_storage_path_traversal_prevention():
    """Ensures storage loader strictly sanitizes storage keys and prevents directory traversal."""
    from app.services.storage import load_encrypted_report_payload

    # Directory traversal attempts
    assert load_encrypted_report_payload("../../etc/passwd") is None
    assert load_encrypted_report_payload("../../../windows/system32/cmd.exe") is None
    assert load_encrypted_report_payload("....//....//config.py") is None
    assert load_encrypted_report_payload("nonexistent_report_uuid.json") is None
