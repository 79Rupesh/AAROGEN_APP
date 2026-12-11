# AAROGEN — WEB-002 Final Remaining Work

1. **BLOCKED BY BACKEND — PHR-001 & VAULT-002 Production Cutover:** Mount `/api/v1/phr/*` in `backend/app/api/v1/router.py` only after completing all 9 prerequisites in `AAROGEN_WEB_002_PRODUCTION_READINESS.md`.
2. **HIGH — Returning-Patient Browser Keystore UX (`frontend-vite/`):** Port `keystore.ts` (encrypted local key-vault unlock, backup, and recovery) from `frontend/` so returning patients do not have to paste raw 32-byte X25519 private keys per session.
3. **BLOCKED BY BACKEND — Booking Time Slots, Branch Selection & Home Collection (`LAB-002` / `BRANCH-002`):** Expose backend slot, branch-scoped booking, and home-collection scheduling endpoints.
4. **LOW — Dynamic QR Matrix Rendering:** Replace the static `<QrCode>` icon in `PatientHealthCardPage.tsx` with a real QR SVG/canvas encoder for `card.qr_payload` while keeping the opaque reference non-secret.
5. **BACKEND LINEAGE HYGIENE:** Reconcile `0011_sync_model_columns` outside the 19-revision Alembic lineage before production migration.
