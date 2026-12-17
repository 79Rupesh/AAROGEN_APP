# AAROGEN BACKUP AND RECOVERY TEST REPORT

## 1. Test Scope (`test_disposable_postgres_backup_and_restore_preserves_health_id`)

Executed against disposable PostgreSQL 18.4 (`pg_dump` -> `psql` into an isolated freshly created database on the same cluster) under both `0029_gateway_002` (`--backend-integration`) and `0019_numeric_health_ids` (`--auth004`).

## 2. Verified Assertions

- `pg_dump --no-owner --no-privileges` produced a non-empty logical backup (>1024 bytes).
- `psql -v ON_ERROR_STOP=1` restored the full schema and data without error.
- `global_patients` row count matched source (`dst_count == src_count`).
- `alembic_version.version_num` matched source (`0029_gateway_002` in `--backend-integration`, `0019_numeric_health_ids` in `--auth004`).
- Disposable restore database was terminated and dropped after verification.
