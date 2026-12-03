# MedConnect India — Doctor Portal Status

**Date:** 2026-11-25  
**Route:** `/dashboard/doctor`  
**API Prefix:** `/api/v1/doctors/*`  

---

## 1. Implemented Backend Endpoints

- `POST /api/v1/doctors/profile/enroll`: Enrolls/updates NMC number, specialization, and clinic name. Always sets `is_doctor_verified = False` (self-entered NMC numbers are never treated as verified).
- `GET /api/v1/doctors/me`: Returns doctor profile, verification status, and live counts of authorized patients, active/pending consents, and shared reports (`Cache-Control: no-store`).
- `GET /api/v1/doctors/laboratories`: Lists active laboratories for consent request targeting.
- `POST /api/v1/doctors/consent-requests`: Validates `permanent_patient_id` (Damm checksum) and verifies the patient has a record at the disclosing lab (returning generic `404` on mismatch to prevent enumeration). Creates a `PENDING` grant.
- `GET /api/v1/doctors/consent-requests`: Lists doctor's submitted requests (masks patient identity until `ACTIVE`).
- `GET /api/v1/doctors/patients`: Lists **only** patients with `ACTIVE`, non-expired consent.
- `GET /api/v1/doctors/reports` & `GET /api/v1/doctors/reports/{id}/encrypted`: Enforces authoritative consent & scope (`SINGLE_ORDER` vs `FULL_HISTORY`), verifies signer key provenance, logs `DOCTOR_REPORT_ACCESSED`, and returns encrypted payload + Ed25519 signature.
- `GET /api/v1/doctors/notifications`: Returns real consent lifecycle audit events.

---

## 2. Limitations & External Blockers

- **External NMC/HPR Verification:** Live National Medical Commission / ABDM HPR verification is not integrated; all self-enrolled doctor accounts remain marked **Unverified Identity**.
- **Doctor Decryption Key Wrapping:** Encrypted patient PDFs use X25519 KEM for the patient's public key. Full client-side PDF decryption by a doctor requires the patient's vault to re-wrap the DEK (`re_encrypted_key_capsule`) for the doctor's X25519 key; until attached, the doctor can inspect verified report metadata and Ed25519 signature authenticity.
