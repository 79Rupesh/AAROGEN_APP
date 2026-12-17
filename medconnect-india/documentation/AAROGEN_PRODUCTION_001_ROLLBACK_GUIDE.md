# AAROGEN — PRODUCTION-001 Rollback Guide

## Safe Rollback Procedure
1. **Application-Only Rollback (No Incompatible Schema Change):**
   - Drain Nginx upstream / stop runtime containers, redeploy previous verified container tag/binary, and verify `/api/v1/health` and `/api/v1/ready`.
2. **Schema-Incompatible Rollback:**
   - **Never** run an older binary blindly against a newer forward-only migration (`0030`/`0031` financial/audit tables).
   - Restore the pre-deployment verified PostgreSQL snapshot into a clean/restored instance (`pg_restore` / `psql`), verify `alembic current`, V1/V2 signatures, financial ledger, and `audit_events` counts, then start the matching previous application version.
3. **Post-Rollback Verification:** Re-run `scripts/staging_preflight.py` and smoke checks before re-enabling traffic.
