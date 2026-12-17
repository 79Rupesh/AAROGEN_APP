# AAROGEN CLINICAL-004 — Doctor Ed25519 Signing & Verification

- **Separate Key Registry:** `doctor_signing_keys` is isolated from `pathologist_signing_keys` and `doctor_encryption_keys` (X25519).
- **Enrollment:** 5-minute HMAC-SHA256 challenge (`POST /doctors/signing-keys/challenge`) + Ed25519 proof-of-possession (`POST /doctors/signing-keys/enroll`). Enrolling a new key rotates prior `ACTIVE` keys to `ROTATED`.
- **Client-Side Signing:** `DoctorVault` (`apps/android/lib/features/doctor/doctor_vault.dart`) holds the Ed25519 seed in `FlutterSecureStorage` (`aarogen.doctor.*.ed25519`), signs `RX|<rx_number>|v<version>|<pdf_sha256>|<doctor_id>|<patient_id>` locally, and wipes in-memory seeds on `lock()`.
- **Verification:** `GET .../pdf` and `GET /prescriptions/verify/{code}` recompute SHA-256 over decrypted PDF bytes and verify Ed25519 against the enrolled key, returning `VERIFIED_SIGNATURE`, `INVALID_SIGNATURE`, `UNSIGNED`, `DRAFT`, or `AMENDED`. Failed signatures record `PRESCRIPTION_SIGNATURE_FAILED`.
