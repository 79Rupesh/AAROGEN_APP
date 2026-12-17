# AAROGEN — SECURITY-002 Database Security

- **Engine Verified:** PostgreSQL 18.4 disposable clusters (`0031_admin_001` single Alembic head verified via `app.integration_migrate` and `run_parity.py`).
- **Least-Privilege Roles:** `medconnect_migrator` (migrations only), `medconnect_app_user` (`NOBYPASSRLS`), `aarogen_auth_reader` (read-only auth parity, verified grant isolation), `aarogen_notification_worker` (outbox delivery only).
- **Row-Level Security:** `FORCE ROW LEVEL SECURITY` verified across clinical, branch sandbox, QC, PHR/Vault (`98 passed` in `--vault002`), and finance/admin tables (`47 passed, 2 skipped` in `--backend-integration`), with connection-pool tenant context cleanup verified in NestJS parity (`32 passed`).
