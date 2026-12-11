# AAROGEN — WEB-003-FIX Patient Lookup Correction

## 1. Root Cause Fixed
- `DoctorPatientsPage.tsx` previously called `GET /api/v1/patients/lookup?query=...`, which mismatched `backend/app/api/v1/patients.py` (`POST /api/v1/patients/lookup`, lab-staff-only phone blind-index lookup).

## 2. Corrected Workflow (`DoctorPatientsPage.tsx`)
- **Authorized Patients Table:** Queries `GET /api/v1/doctors/patients` and filters authorized patients locally by name or 14-digit Health ID.
- **Request Access by 14-Digit Health ID:**
  - Validates 14-digit numeric Health ID (or `MC-...` legacy ID) format locally without treating Health ID as an authentication secret.
  - Submits `POST /api/v1/doctors/consent-requests` with `permanent_patient_id`, `disclosing_laboratory_id` (from `GET /api/v1/doctors/laboratories`), `scope`, `purpose` (`>= 5` chars), and `duration_hours` (`1–720`).
  - Never calls `/patients/lookup` and never exposes patient identity or medical records before patient approval.
