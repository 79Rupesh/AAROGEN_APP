# AAROGEN — WEB-003 Remaining Work

1. **BLOCKED BY BACKEND — Consultation Drafts, Amendments & Appointments:** Add backend endpoints for consultation draft saving, amendment versioning, and appointment scheduling.
2. **BLOCKED BY BACKEND — Diagnosis Code Catalog & Doctor Ed25519 Prescription Signing:** Add backend diagnosis code search and clinician Ed25519 prescription signing/verification endpoints if required for e-prescription provenance.
3. **BLOCKED BY BACKEND — Doctor Lab Order History, Pricing, Branches & Slots (`LAB-002` / `BRANCH-002`):** Expose pricing, branch selection, order history, and slot/home-collection contracts on `/doctors/consents/{id}/catalog` and `/doctors/test-orders`.
4. **BLOCKED BY BACKEND — PHR-001 & VAULT-002 Router Mount:** Mount `/api/v1/phr/*` in `backend/app/api/v1/router.py` after production KMS/S3/AV/migration readiness so doctors can view patient-uploaded VAULT-002 documents under consent.
5. **NEXT MILESTONE — Laboratory Portal (`WEB-004`):** Not started in `frontend-vite/` per milestone boundary.
