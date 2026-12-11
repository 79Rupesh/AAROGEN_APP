# AAROGEN PHR-001 — Longitudinal Patient Health Record Architecture

**Date:** 2026-12-08  
**Status:** Backend foundation implemented & verified in isolated `phr_sandbox` schema (`backend/app/phr/`). Production routes, migrations, and clinical writers remain untouched.

## Identity & Existing Model Reuse
- **Reused Patient Identity:** `GlobalPatient.id` (UUID) and 14-digit `permanent_patient_id` (`health_id_v1`), preserving `legacy_patient_id` (`MC-P-*`) resolution without creating duplicate patients or auto-merging identities.
- **Reused Existing Models & Crypto:** `GlobalPatient`, `LabPatientRecord`, `TestOrder`, `DiagnosticReport`, `User`, `LaboratoryMembership`, `app.core.security.decode_access_token`, and `app.core.crypto` (AES-256-GCM + tenant DEK wrapping).
- **New Isolated PHR Entities (`backend/app/phr/models.py`):** `PHRRecordSource`, `PHRMedicalRecord`, `PHRMedicalRecordVersion`, `PHRMedicalDocument`, `PHRConsentGrant`, `PHRAccessLog`.

## Record Provenance & Non-Destructive Versioning
- **Laboratory Reports:** Only `OrderStatus.COMPLETED` + `ReportStatus.FINAL|AMENDED` + non-empty `signature_ed25519` reports can be linked by an active `PATHOLOGIST` or `LAB_ADMIN`, preserving `content_sha256` and `signature_ed25519`.
- **Doctor Records:** Require `User.is_doctor=True` and active patient ownership/consent; amendments append a new `PHRMedicalRecordVersion` (`is_amendment=True`) without overwriting prior versions.
- **Patient Uploads:** Strictly marked `verification_status="UNVERIFIED"` and `provenance="PATIENT_UPLOADED"` until verified by an authorized clinician.
