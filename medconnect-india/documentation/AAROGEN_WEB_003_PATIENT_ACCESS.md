# AAROGEN — WEB-003 Patient Access & Consent

## 1. Patient Search (`DoctorPatientsPage.tsx`)
- Lists active, non-expired authorized patients from `GET /api/v1/doctors/patients`.
- Provides 14-digit Permanent Health ID identity confirmation via `GET /api/v1/patients/lookup?query=...` with an explicit security notice that Health ID is not an authentication credential and never grants medical record access alone.

## 2. Consent Management (`DoctorConsentPage.tsx`)
- Loads disclosing laboratories from `GET /api/v1/doctors/laboratories`.
- Submits `PENDING` consent requests (`POST /api/v1/doctors/consent-requests`) with `permanent_patient_id`, `disclosing_laboratory_id`, `scope` (`FULL_HISTORY` | `SINGLE_ORDER`), `purpose`, and `duration_hours`.
- Lists all requests (`GET /api/v1/doctors/consent-requests`) showing `ACTIVE`, `PENDING`, `REJECTED`, `REVOKED`, and `EXPIRED` states with masked `PROTECTED-UNTIL-APPROVED` identity until patient approval.
- Doctors cannot approve or grant consent on behalf of a patient.
