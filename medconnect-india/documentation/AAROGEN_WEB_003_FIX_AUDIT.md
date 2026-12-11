# AAROGEN — WEB-003-FIX Audit

**Milestone:** `WEB-003-FIX — Doctor Patient Lookup Contract Correction & Workflow Hardening`  
**Date:** 2026-12-09

## 1. Backend Contract Verification
- **`backend/app/api/v1/patients.py` (`/api/v1/patients/lookup`):**
  - Method: `POST` (not `GET`), accepting `PatientLookupRequest` (`phone_number` blind-index lookup).
  - Authorization: Strictly restricted to active laboratory staff (`is_lab_staff`); returns `403` for doctors.
- **`backend/app/api/v1/doctors.py` (`/api/v1/doctors/consent-requests` & `/api/v1/doctors/patients`):**
  - `POST /api/v1/doctors/consent-requests` (`DoctorConsentRequestCreate`): accepts `permanent_patient_id` (14-digit Health ID or legacy printed card ID), `disclosing_laboratory_id`, `scope` (`FULL_HISTORY` | `SINGLE_ORDER`), `purpose` (min 5, max 255 chars), `duration_hours` (1–720, default 72).
  - Validates Health ID checksum (`422`), returns generic `404` if patient/lab not matched (no PII leak), and creates `PENDING` `ConsentGrant` (`201`).
  - `GET /api/v1/doctors/patients`: returns ONLY patients with `ACTIVE`, non-expired consent grants.

## 2. Corrections Applied
- Removed `GET /patients/lookup?query=...` from `frontend-vite/src/pages/doctor/DoctorPatientsPage.tsx`.
- Implemented privacy-preserving `POST /api/v1/doctors/consent-requests` workflow directly in `DoctorPatientsPage.tsx` and aligned `duration_hours` bounds (`1–720`, default `72`) in `DoctorConsentPage.tsx`.
