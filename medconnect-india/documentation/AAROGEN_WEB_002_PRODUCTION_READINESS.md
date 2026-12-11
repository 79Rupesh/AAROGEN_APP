# AAROGEN — WEB-002 Production Readiness Assessment

**Classification:** **VERIFIED FOR SANDBOX TESTING** (Not approved for production)

## 1. Confirmed Isolation Boundaries
- `backend/app/api/v1/router.py` does NOT mount `app.phr` (`PHR-001` / `VAULT-002`) or `branch_sandbox`.
- `run_parity.py --vault002` confirmed `Public relation/column/ACL snapshot matched before and after VAULT-002.`

## 2. Mandatory Prerequisites Before Production Activation
1. **Approved Alembic Migration Lineage:** Reconcile `0011_sync_model_columns` (reported outside the 19-revision lineage by `run_parity.py`) and approve `phr_sandbox` schema migration into production.
2. **Database Migration & Rollback Rehearsal:** Execute full upgrade/downgrade rehearsal on representative production-volume PostgreSQL snapshots.
3. **Production KMS Custody:** Replace sandbox/test wrapping keys with production KMS custody and key-rotation policies.
4. **S3 IAM Prefix Isolation:** Enforce tenant/patient prefix-scoped IAM policies and private bucket access (no public storage URLs).
5. **Live Antivirus Scanner Readiness:** Deploy live malware scanning (e.g., ClamAV/ICAP) with signed scan verdicts before document release.
6. **Backup & Restore RPO/RTO Acceptance:** Sign off on automated encrypted backup, point-in-time recovery, and RPO/RTO drills.
7. **Monitoring & Alerting:** Enable audit-failure alerts, 401/403 anomaly alerts, and KMS/storage health probes.
8. **Authorization Review:** Independent security sign-off on PHR/VAULT/consent/RLS policies and `frontend-vite` keystore UX.
9. **Explicit Release Approval:** Formal cutover sign-off before mounting `/api/v1/phr/*` in `backend/app/api/v1/router.py`.
