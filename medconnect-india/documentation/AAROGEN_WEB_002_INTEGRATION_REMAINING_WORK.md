# AAROGEN — WEB-002 Integration Remaining Work

1. **BLOCKED BY BACKEND — Mount PHR-001 & VAULT-002 Production Routes:** Mount approved `/api/v1/phr/*` routes in `backend/app/api/v1/router.py` after DB migration and KMS/S3/malware-scanner readiness.
2. **BLOCKED BY BACKEND — Appointment Slots & Home Collection (`LAB-002`):** Implement backend slot and home-collection endpoints.
3. **MEDIUM — Returning Browser Keystore UX:** Port `keystore.ts` (encrypted local key-vault unlock/backup) from `frontend/` if returning patients should not paste raw X25519 keys per session.

*(Resolved: PostgreSQL 18.4 server binaries at `D:\Program Files\PostgreSQL\18\bin` + `pypdf-7.3.1` enabled `run_parity.py --vault002` to pass 98/98 tests.)*
