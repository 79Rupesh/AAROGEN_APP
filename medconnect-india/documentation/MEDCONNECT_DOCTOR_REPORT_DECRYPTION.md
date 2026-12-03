# MedConnect India — Doctor Report Decryption & Verification

## 1. Identity & Authorization Gates (Fail-Closed)
Before a doctor can decrypt any patient diagnostic PDF:
1. **Doctor Identity Verification (`is_doctor_verified`):**
   - Self-entered NMC registration numbers always keep `is_doctor_verified = False`.
   - `GET /api/v1/doctors/reports/{report_id}/capsule` returns `403 Forbidden` if `is_doctor_verified` is `False`.
   - `GET /api/v1/doctors/reports/{report_id}/encrypted` omits `re_encrypted_key_capsule` (`decryption_allowed = False`) for unverified doctors, and in `production` also withholds `ciphertext` and `nonce`.
2. **Active Consent & Scope Check:**
   - Verified `ConsentGrant` must belong to `current_user.id`, `global_patient_id`, and `disclosing_tenant_id`, with `status == ACTIVE`, `expires_at > now`, and `scope` covering the target order/report.
3. **Capsule & Key State Check:**
   - `DoctorReportKeyCapsule` must have `is_revoked == False`.
   - Linked `DoctorEncryptionKey` must have `status == "ACTIVE"` and `key_version == capsule.doctor_key_version`.

## 2. Browser-Side Decryption & Verification Pipeline
In `frontend/src/app/dashboard/doctor/page.tsx`:
1. Doctor unlocks their local **Doctor Cryptographic Vault** (`unlockDoctorVault`) using their passphrase; the X25519 private key stays in volatile browser memory.
2. Doctor selects **Verify Signature & Access** on an authorized report.
3. Browser downloads the encrypted report bundle (`Cache-Control: no-store`).
4. Browser calls `decryptReportPdf(ciphertext, nonce, re_encrypted_key_capsule, doctorPrivateKey, re_encrypted_key_capsule.aad_context)`:
   - Computes X25519 shared secret with `ephemeral_public_key`.
   - Derives 256-bit KEK via HKDF-SHA256.
   - Decrypts 32-byte DEK via AES-256-GCM **with `aad_context`**. Any tampering, replay, or cross-patient/cross-report substitution fails GCM tag verification.
   - Decrypts PDF ciphertext with DEK via AES-256-GCM.
5. Browser computes `SHA-256` of the decrypted PDF `Blob` (`computeBlobSha256Hex`) and verifies:
   - `computedSha256 === bundle.content_sha256`
   - `bundle.metadata_payload` contains `computedSha256`
   - `verifyReportSignature(metadata_payload, signature_ed25519, signer_public_key_hex)` is `true`
6. If any check fails, decryption/display aborts and the report is **never** shown as verified.
7. On success, an in-memory `Blob` URL renders in an `<iframe>` and is immediately revoked (`URL.revokeObjectURL`) when the modal closes or the vault is locked.

## 3. Revocation Behavior
- Revoking consent (`POST /api/v1/consent/{id}/revoke`) immediately sets `ConsentGrant.status = REVOKED` and marks all `DoctorReportKeyCapsule` rows for that consent as `is_revoked = True`.
- Future capsule and report fetches are immediately blocked (`403 Forbidden`).
- **Remote Recall Limitation:** Cryptographic revocation cannot delete or recall PDF copies that an authorized doctor has already decrypted and saved locally prior to revocation.
