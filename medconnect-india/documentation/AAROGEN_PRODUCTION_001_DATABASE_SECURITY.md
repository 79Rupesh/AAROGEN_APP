# AAROGEN — PRODUCTION-001 Database Security

- **Engine:** PostgreSQL 18.4 verified (`0031_admin_001` single head).
- **Role Separation:**
  - `medconnect_migrator`: schema migrations only (excluded from runtime `backend` in `docker-compose.yml` & `docker-compose.staging.yml`).
  - `medconnect_app_user`: runtime clinical/financial writer (`NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOBYPASSRLS`).
  - `aarogen_auth_reader`: read-only NestJS parity role (`transaction_read_only = on`).
  - `aarogen_notification_worker`: scoped outbox worker.
- **Row-Level Security:** `FORCE ROW LEVEL SECURITY` across tenant, patient, branch, QC, PHR/Vault, and finance tables; connection-pool context cleanup verified in NestJS parity (`32 passed`).
- **Network Isolation:** Bound to private network / loopback (`listen_addresses=127.0.0.1` in staging Compose); SSL/TLS (`verify-full`) required for future remote managed DB.
