# MedConnect India — Patient-to-Doctor Zero-Knowledge Key Sharing

## 1. Existing Cryptographic Architecture
- **Patient Keypair & Vault (`frontend/src/lib/keystore.ts`, `frontend/src/lib/crypto.ts`):**
  - Curve: X25519 (`@noble/curves/ed25519.js`).
  - Private-key protection: PBKDF2-HMAC-SHA256 (600,000 iterations, random 16-byte salt, random 12-byte IV) + AES-256-GCM wrapping into `EncryptedVaultEnvelope` stored in `localStorage`.
  - Volatile memory: Raw private keys exist only in JS module memory while unlocked (`lockVault()` scrubs typed arrays with `.fill(0)`).
  - Public key stored on `GlobalPatient.patient_public_key` via `PUT /api/v1/patients/me/public-key`.
- **Report Encryption & Signing (`backend/app/services/report_generator.py`, `backend/app/core/crypto.py`):**
  - Random 256-bit Document Encryption Key (DEK) encrypts the generated PDF with AES-256-GCM (96-bit nonce, 128-bit authentication tag).
  - DEK is encapsulated for the patient's X25519 public key via ephemeral X25519 ECDH + HKDF-SHA256 (`info="medconnect-dek-encapsulation"`) + AES-256-GCM and stored in `report_key_capsules`.
  - Pathologist signs canonical report metadata (including `content_sha256` of the PDF) with Ed25519 (`DiagnosticReport.signature_ed25519`).

## 2. Doctor X25519 Key Enrollment, PoP, Rotation & Revocation
- **Model (`doctor_encryption_keys`, `doctor_key_challenges` in migration `0010_doctor_key_rewrapping`):**
  - Doctors create a separate local **Doctor Cryptographic Vault** (`medconnect_doctor_vault_envelope`) in the browser.
  - **Proof of Possession (PoP):**
    1. Browser calls `POST /api/v1/doctors/encryption-key/challenge` with `public_key_b64`.
    2. Backend generates an ephemeral X25519 keypair + 16-byte nonce, wraps the ephemeral private key with `SECRET_KEY` HKDF, and stores a 5-minute single-use challenge.
    3. Browser computes `shared = X25519(doctor_priv, server_ephemeral_pub)`, derives `pop_key = HKDF-SHA256(shared, salt=nonce, info="medconnect-doctor-key-pop")`, and signs `enroll:{user_id}:{public_key_b64}:{challenge_nonce_b64}` with HMAC-SHA256.
    4. `POST /api/v1/doctors/encryption-key` verifies the MAC in constant time, rotates any previous `ACTIVE` key to `ROTATED`, increments `key_version`, and stores the canonical SHA-256 `key_fingerprint`.
  - **Revocation:** `POST /api/v1/doctors/encryption-key/revoke` marks the key `REVOKED` and sets `is_revoked=True` on all `doctor_report_key_capsules` bound to that `doctor_key_id`.

## 3. Patient-to-Doctor Key Re-Wrapping & AAD Binding
- When a patient reviews a pending consent request in **Manage Doctor Access**, the UI displays:
  - Doctor name, clinic, and **Verification Status** (`Verified Doctor` vs `Unverified Identity`).
  - Doctor **X25519 Key Fingerprint** and version.
  - Exact list of covered reports (`shared_reports`).
- On explicit confirmation in the patient's browser:
  1. Patient's browser fetches `/patients/reports/{report_id}/encrypted` and unwraps the report's 256-bit DEK locally using the patient's unlocked X25519 private key.
  2. Browser constructs canonical **Additional Authenticated Data (AAD)**:
     `medconnect:v1:consent={consent_id}:patient={global_patient_id}:doctor={doctor_user_id}:report={report_id}:dkey_ver={doctor_key_version}:dkey_fp={doctor_key_fingerprint}`
  3. Browser wraps the DEK for the doctor's X25519 public key using ephemeral X25519 + HKDF-SHA256 + AES-256-GCM with that `aad_context`, scrubs transient key buffers (`fill(0)`), and uploads only the encrypted capsule to `POST /api/v1/consent/{consent_id}/capsules`.
- **Zero-Knowledge Guarantee:** The backend never receives plaintext patient private keys, plaintext doctor private keys, plaintext DEKs, or decrypted PDFs.
