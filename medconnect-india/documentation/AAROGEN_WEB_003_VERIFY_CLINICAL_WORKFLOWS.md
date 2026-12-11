# AAROGEN — WEB-003-VERIFY Clinical Workflows

- **Consultations & Clinical Notes (`POST`/`GET /api/v1/doctors/clinical-entries`):** Verified against `clinical_entries.py`. Enforces `is_doctor_verified`, `ACTIVE` `FULL_HISTORY` + `clinical_access=True`, and `set_config('app.clinical_user', ...)`.
- **Append-Only Preservation:** `DoctorClinicalEntryPage.tsx` prevents in-flight duplicate submissions and never overwrites historical entries.
- **Missing Backend APIs Confirmed:** No consultation draft-save, no clinical amendment/versioning endpoints, no appointment schedule API, and no diagnosis code catalog endpoint (`/doctors/diagnosis-codes`).
- **Lab Orders (`GET /doctors/consents/{id}/catalog`, `POST /doctors/test-orders`):** Verified; missing branch selection, catalog pricing, doctor order history, appointment slots, and home collection are disclosed without fabrication.
