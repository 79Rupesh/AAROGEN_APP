# AAROGEN — PRODUCTION-001 Backup & Restore

- **Measured Disposable PostgreSQL 18.4 Restore (`run_production001_workload_and_e2e.py`):**
  - `pg_dump` duration: `0.41 s`
  - `psql` restore into isolated `aarogen_restore_verify_test`: `1.52 s`
  - Post-restore row integrity verified: `finance_ledger_entries=4`, `finance_refund_requests (COMPLETED)=1`, `audit_events=10`.
- **Target Staging/Production Objectives (Targets until live staging drill):** RPO <= 15 minutes (WAL archiving), RTO <= 2 hours, encrypted off-host snapshots with separate backup operator permissions.
