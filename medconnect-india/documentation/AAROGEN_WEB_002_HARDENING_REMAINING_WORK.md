# AAROGEN — WEB-002-HARDENING Remaining Work

1. **BLOCKED BY BACKEND — PHR-001 & VAULT-002 Production Cutover:** Mount `/api/v1/phr/*` in `backend/app/api/v1/router.py` only after completing Alembic lineage reconciliation (`0011_sync_model_columns`), DB upgrade/rollback rehearsal, production KMS custody, S3 IAM prefix isolation, live antivirus scanner, RPO/RTO acceptance, monitoring/alerting, and authorization sign-off.
2. **BLOCKED BY BACKEND — Booking Slots, Branch Selection & Home Collection (`LAB-002` / `BRANCH-002`):** Implement backend slot, branch-scoped booking, and home-collection endpoints.
3. **PORTAL SCOPE — Doctor & Laboratory Portals:** Not started in `frontend-vite/` per milestone scope; scheduled for subsequent milestones.
