# AAROGEN — WEB-002-VERIFY Remaining Work

1. **BLOCKED BY BACKEND — Mount PHR-001 & VAULT-002 Routes:** Expose approved `/api/v1/phr/*` routes in `backend/app/api/v1/router.py` with production S3/KMS & malware scanning before enabling live PHR timeline/upload/download.
2. **HIGH — Port X25519 Keystore & Report Decryption:** Port `@noble/curves` + `@noble/hashes` envelope decryption from `frontend/` into `frontend-vite/` for `/patients/reports/{id}/encrypted`.
3. **BLOCKED BY BACKEND — Appointment Slots & Home Collection (`LAB-002`):** Implement backend slot and home-collection endpoints before adding slot pickers to `PatientBookingPage.tsx`.
4. **MEDIUM — Live Isolated PostgreSQL Re-run:** Re-run `python backend-nest/test/run_parity.py --vault002` in the configured PostgreSQL environment alongside Playwright E2E parity tests.
