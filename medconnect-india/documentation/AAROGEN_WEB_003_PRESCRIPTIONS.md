# AAROGEN — WEB-003 E-Prescriptions

## 1. Implementation (`DoctorClinicalEntryPage.tsx` with `mode="prescriptions"`)
- Validates structured medicine rows (`name`, optional `strength`, `dosage`, `frequency`, `duration`, optional `instructions`) and optional `advice`.
- Submits to `POST /api/v1/doctors/clinical-entries` with `details: { kind: "Prescription", medicines, advice }`.
- Displays recorded prescription history from `GET /api/v1/doctors/clinical-entries`.
- **Honest Signing Boundary:** Backend encrypts `ClinicalEntry` server-side with `wrap_tenant_dek`. Because no separate doctor Ed25519 prescription-signing endpoint exists on the backend, the UI never claims client-signed Ed25519 prescription provenance.
