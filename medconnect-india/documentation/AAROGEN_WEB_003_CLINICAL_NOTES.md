# AAROGEN — WEB-003 Clinical Notes & Diagnosis

## 1. Implementation (`DoctorClinicalEntryPage.tsx` with `mode="notes"`)
- Supports both discriminated schemas in `POST /api/v1/doctors/clinical-entries`:
  - `kind: "Clinical note"` (`assessment`, optional `advice`)
  - `kind: "Diagnosis"` (`diagnosis`, optional `code`, optional `notes`)
- Does not invent diagnosis codes or provide automated clinical diagnosis; `code` is optional clinician-entered text because no backend diagnosis catalog endpoint exists.
- Preserves append-only clinical history without overwriting finalized entries.
