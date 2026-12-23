# AAROGEN — STAGING-001 Deployment & Rollback Runbook

## 1. Pre-Deployment Gates
1. Verify clean source and strict configuration:
   - `ENVIRONMENT=staging python scripts/staging_preflight.py`
   - Confirm `single_alembic_head=0034_core_integrity_0034` and `yaml_strict=PASS`.
2. Verify all staging secrets (`POSTGRES_*`, `REDIS_PASSWORD`, `SECRET_KEY`, `OTP_PEPPER`, `GRAFANA_ADMIN_PASSWORD`) are injected from an isolated secret store (never shared with production).
3. Take a pre-deployment PostgreSQL backup (`pg_dump -Fc`) and verify restore integrity before upgrading.

## 2. Deployment Sequence
1. Start `postgres` and `redis` and wait for healthy status.
2. Run one-shot `migrate` job (`medconnect_migrator`: `alembic upgrade head`).
3. Start `backend`, `backend-nest`, `worker`, `frontend`, `vite`, and `nginx` (and optional `--profile monitoring` for `prometheus` + `grafana` bound to `127.0.0.1`).
4. Verify `/api/v1/ready`, `/nest-health` (loopback only), and `/api/v1/metrics` (loopback only).

## 3. Rollback Procedure
1. Stop `backend`, `backend-nest`, and `worker` cleanly.
2. Restore previous verified application images/binaries (`0.10.5+17` Android / `0.4.6` Windows / previous backend image).
3. **Database Compatibility:** Never auto-downgrade a schema where data loss could occur. If a forward migration introduced an incompatible change, restore from the pre-deployment `pg_dump -Fc` backup into a clean instance and re-verify `finance_ledger_entries` balance (`unbalanced=0`) before reopening traffic.
