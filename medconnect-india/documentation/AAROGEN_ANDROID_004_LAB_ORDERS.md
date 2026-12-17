# Laboratory orders

Selecting a grant determines the disclosing laboratory. In the testing service the eligible branch list is filtered by laboratory_id. The screen uses the actual branch catalog, supports test selection and clinician-entered indication, and requires review. It submits to the corresponding doctor-orders endpoint. The clinic service without a configured booking origin uses the consent catalog and test-orders API. A failed branch request never falls back to a different service.

GET /api/v1/doctors/consents/{consent_id}/orders returns up to 50 recent references, status and timestamps for that doctor and grant with a matching patient, tenant and creation event. Branch tracking additionally checks the branch record origin. See backend/app/api/v1/clinical_entries.py and backend/app/booking/app.py. The UI refreshes history after a successful write. A replay is scoped to the same operation as described in the clinical workflows report.

This action does not book a patient slot or authorize bench work, quality control, report release or patient billing. Patient-facing visibility of completed reports is separate from the pending doctor order queue.
