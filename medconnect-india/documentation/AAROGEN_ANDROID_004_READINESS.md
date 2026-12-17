# AAROGEN — ANDROID-004 Readiness (Native Doctor App)

## Scope

Prepares `ANDROID-004` inside the existing `apps/android/` Flutter application (`com.aarogen.health`, currently `0.3.1+4`). **Do not create a duplicate Android application.**

## Audited Reusable Backend Contracts

1. **Authentication & Doctor Identity (`backend/app/api/v1/auth.py`, `doctors.py`):**
   - Reuse existing `apps/android/lib/features/auth/` (`auth_service.dart`, `session_controller.dart`) with bearer tokens + `UserSession` revocation/expiry enforcement.
   - Doctor profile, verification status (`is_doctor_verified`), and registration/qualification fields from `/api/v1/doctors/*` (unverified doctors must never be shown as verified).
2. **Patient Consent & Access (`doctors.py`, `consent.py`):**
   - `POST /api/v1/doctors/consent-requests` using 14-digit Health ID + purpose/scope (`duration_hours` `1–720`). Never use `POST /api/v1/patients/lookup` (restricted to `is_lab_staff`).
   - Consent listing/status checks; enforce server-side denial on missing/expired/revoked consent.
3. **Clinical Entries & Test Orders (`backend/app/api/v1/clinical_entries.py`):**
   - `POST /api/v1/doctors/clinical-entries` (consultation, notes, diagnosis, prescription)
   - `GET /api/v1/doctors/clinical-entries`
   - `GET /api/v1/doctors/consents/{consent_id}/catalog`
   - `POST /api/v1/doctors/test-orders`
4. **Doctor X25519 Keystore & Report Decryption (`doctors.py`, `apps/android/lib/features/patient/report_crypto.dart`):**
   - Reuse existing X25519 PoP challenge/enrollment (`POST /api/v1/doctors/encryption-key/challenge`, `POST /api/v1/doctors/encryption-key`) and PBKDF2-HMAC-SHA256 + AES-256-GCM encrypted backup envelope (`AAROGEN-ANDROID-CRYPTO-BACKUP-COMPATIBILITY.md`).
   - Reuse `GET /api/v1/doctors/reports/{report_id}/capsule` + Ed25519 signature + SHA-256 PDF digest verification + owned buffer cleanup (`private_pdf.dart`).

## Explicit Backend Blockers (Must Be Disclosed as Unavailable in ANDROID-004)

- Consultation draft-save API (missing).
- Clinical note / finalized prescription amendment APIs (missing).
- Dedicated diagnosis catalog / ICD-10 search API (missing).
- Doctor Ed25519 prescription-signing endpoint (missing — never mark unsigned prescriptions as signed).
- Lab appointment-slot & branch pricing APIs remain sandbox-only (`LAB-002` / `booking_sandbox`).

## Next Implementation Checkpoint

- Implement `apps/android/lib/features/doctor/` (Dashboard, Consent Request by Health ID, Clinical Entries & Orders, Doctor X25519 PoP Keystore + Backup Import/Export, Authorized Encrypted Report Viewer) and wire role routing in `apps/android/lib/app/app.dart` without altering verified Patient (`ANDROID-003-FIX`) or Lab QR scanner features.


## 12 December 2026 | Follow-up

The scope and next-checkpoint instructions above describe the earlier 0.3.1+4 baseline. The Doctor workspace now exists. Use [ANDROID-004 closure](AAROGEN_ANDROID_004_CLOSURE.md) for the 0.4.0+5 evidence and current activation limits.
