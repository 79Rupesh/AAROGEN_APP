# AAROGEN DATABASE ROLE VERIFICATION

14 December 2026 · TEST ONLY · Production BLOCKED

## Provisioning and runtime

The parity command `python -u backend-nest/test/run_parity.py --backend-integration` initializes a new loopback, SCRAM-protected PostgreSQL 18.4 cluster. It runs the actual SQL body of `infrastructure/docker/postgres/init-db.sh` with psql -X and ON_ERROR_STOP, then `integration-roles.sql`. The database is aarogen_auth004_test, owned by fixture_admin. The cluster and random credentials are disposable.

| Identity | Allowed | Verification |
| --- | --- | --- |
| fixture_admin | Bootstrap roles, extensions, test setup and isolated replay | Never forwarded by integration_stage to the API, Nest, Android, Windows or Vite |
| medconnect_migrator | Database CREATE for schemas and object ownership, no role or database creation | `app/integration_migrate.py` checks flags, serializes work with an advisory lock, runs Alembic to 0029 and installs isolated PHR RLS |
| medconnect_app_user | Existing application grants, guarded by tenant/actor policy | No DDL role and no migration password. Version ledger write grants revoked |
| aarogen_auth_reader | USAGE and the columns listed in `backend-nest/prisma/auth-reader-grants.sql` | Read-only transactions. A full users read and user updates are refused |
| aarogen_notification_worker | USAGE and take, finish and confirm_receipt functions | Base outbox read refused. Uses `app/integration_worker.py` with synthetic transport |

All four non-admin roles have NOSUPERUSER, NOCREATEDB, NOCREATEROLE and NOBYPASSRLS. Existing defaults for public-schema runtime objects are retained pending a full table-by-table privilege review. No grant was added to permit a passing readiness probe. The booking publisher has independent grants in the LAB-002 runner and is not a container login. No production schema was altered.

The image targets PostgreSQL 18.4 with the new versioned parent volume convention documented by the [official image](https://github.com/docker-library/docs/blob/master/postgres/README.md#pgdata). PG16 incompatibility was never demonstrated. Both uuid-ossp and pgcrypto are installed. Host pg_dump and pg_restore must match the server major. Runtime and migration commands are separate in Compose. A failed job blocks all three dependent processes. Rehearsal uses a fresh cluster each time.
