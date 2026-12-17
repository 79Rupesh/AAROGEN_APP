# AAROGEN — PRODUCTION-001 Deployment Guide

## Controlled Staging Deployment Sequence
1. **Preflight Validation:** Run `python scripts/staging_preflight.py` (verifies `ENVIRONMENT=staging`, blocks `production`, confirms single Alembic head `0031_admin_001`).
2. **Backup Gate:** Take verified PostgreSQL snapshot (`pg_dump`) before any schema migration.
3. **Isolated Migration Job:** Run `medconnect_migrator` migration container/job (`restart: "no"`) — never expose `MIGRATION_DATABASE_URL` to runtime `backend`.
4. **Service Startup:** Start `postgres`, `redis`, `backend` (`medconnect_app_user`), `backend-nest` (`aarogen_auth_reader`), `frontend-vite`, `frontend`, `notification-worker`, and `nginx`.
5. **Readiness & Metrics Smoke:** Verify `GET /api/v1/health`, `GET /api/v1/ready`, `GET /api/v1/metrics` (`aarogen_database_up 1`), and Nginx `/nginx-health`.
6. **Stop on Failure:** Abort cutover immediately if any readiness probe, RLS check, or smoke test fails.
