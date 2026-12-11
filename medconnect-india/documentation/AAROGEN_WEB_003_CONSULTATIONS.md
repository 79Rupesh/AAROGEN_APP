# AAROGEN — WEB-003 Consultations

## 1. Implementation (`DoctorClinicalEntryPage.tsx` with `mode="consultations"`)
- Filters authorized patients to `ACTIVE`, `FULL_HISTORY`, `clinical_access === true` grants from `GET /api/v1/doctors/patients`.
- Submits append-only consultations to `POST /api/v1/doctors/clinical-entries` with `details: { kind: "Consultation", complaint, findings }`.
- Displays chronological consultation history from `GET /api/v1/doctors/clinical-entries`.
- Prevents duplicate submissions while in flight (`submitting` guard) and discloses that entries are append-only (no draft update or silent overwrite endpoints exist on the backend).
