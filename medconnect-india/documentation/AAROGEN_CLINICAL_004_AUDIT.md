# AAROGEN CLINICAL-004 — Prerequisite & Repository Audit

Date: 2026-12-12

## 1. Prerequisite Verification (Phase 0)

- **ANDROID-004 (`0.4.0+5`):** Verified in repository (`apps/android/lib/features/doctor/`, `apps/android/build/verified/AAROGEN-ANDROID-004-debug.apk`, SHA-256 `ec08c04cad6624e7b911deac48622d99ed18a0ac1006f565134a93982e7e35ce`). Status: **VERIFIED WITH LIMITATIONS** across software, isolated security, and emulator acceptance (physical device `NOT EXECUTED`).
- **SECURITY-001 & SECURITY-001-FIX:** Verified (`0025_security_001_mfa`, Argon2id rehash on login, TOTP MFA + recovery codes, Redis RESP2 rate limiting, Android SPKI pinning, native integrity signals, `.github/workflows/security.yml`).

## 2. Clinical Contract Gap Matrix (Pre-CLINICAL-004 -> Post-CLINICAL-004)

| Feature | Pre-CLINICAL-004 | Post-CLINICAL-004 |
| --- | --- | --- |
| Consultation Drafts & Lifecycle | Missing (`ClinicalEntry` append-only only) | Implemented (`DRAFT`, `FINALIZED`, `AMENDED`, `CANCELLED` in `clinical_consultations`) |
| Clinical Record Versioning | Missing | Implemented (`version`, `parent_consultation_id`, `root_consultation_id`, `amendment_reason`) |
| Diagnosis Catalog | Free-text/manual code only | Manual clinical description + optional `diagnosis_code`/`diagnosis_catalog_version`; **licensed ICD-10/ICD-11 catalog import remains BLOCKED** |
| Prescription Drafts & Issuance | Unsigned `ClinicalEntry` only | Implemented (`clinical_prescriptions` with `DRAFT`, `UNSIGNED_ISSUED`, `SIGNED`, `AMENDED`, `CANCELLED`) |
| Prescription PDF Generation | Missing | Implemented (`PrescriptionPDFService` via ReportLab, encrypted at rest with `wrap_tenant_dek`) |
| Doctor Ed25519 Signing | Missing | Implemented (`doctor_signing_keys` + PoP challenge/enroll + `/prepare-issue` + `/issue` + `/revoke`) |
| Prescription QR Verification | Missing | Implemented (`GET /prescriptions/verify/{code}` minimal-data, rate-limited, zero PHI) |
| Doctor Appointments | Missing (`lab-booking` is lab-only) | Implemented (`doctor_availability_slots`, `doctor_appointments`, atomic booking, conflict/overlap prevention) |
