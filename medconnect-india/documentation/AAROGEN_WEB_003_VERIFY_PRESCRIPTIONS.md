# AAROGEN — WEB-003-VERIFY Prescriptions

- **Schema Parity (`clinical_entries.py`):** `Prescription` requires `medicines` (`min_length=1`, each with `name`, `dosage`, `frequency`, `duration`, optional `strength` and `instructions`) and optional `advice`.
- **Encryption & Provenance:** Backend encrypts `ClinicalEntry` server-side using `wrap_tenant_dek(details, grant.id)` and records `CLINICAL_ENTRY_CREATED` audit event.
- **Missing Doctor Ed25519 Rx Signing:** No clinician Ed25519 prescription-signing endpoint exists on the backend. `DoctorClinicalEntryPage.tsx` (`mode="prescriptions"`) explicitly discloses this and never marks prescriptions as Ed25519-signed.
