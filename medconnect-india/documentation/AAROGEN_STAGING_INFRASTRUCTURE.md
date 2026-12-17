# AAROGEN STAGING INFRASTRUCTURE

## 1. Multi-Service Compose (`infrastructure/docker/docker-compose.staging.yml`)

- `postgres` (`postgres:16-alpine`): `internal_db_net` only, `no-new-privileges:true`, initializes `medconnect_migrator` & `medconnect_app_user`.
- `redis` (`redis:7-alpine`): `internal_db_net` only, `requirepass`, `cap_drop: ALL`.
- `backend` (FastAPI): `ENVIRONMENT=staging`, `REDIS_URL`, `healthcheck` on `/api/v1/ready`.
- `backend-nest` (NestJS read-only): `aarogen_auth_reader`, port `4000`, `healthcheck` on `/api/v1/health`.
- `frontend` (Next.js 15): `NODE_ENV=production`, internal port `3000`.
- `nginx` (`nginx:1.27-alpine`): `nginx.staging.conf` exposing `80`/`443` on `public_net`.

## 2. Host Constraints

- `docker` and `nginx` are not installed on this Windows development host, so live container orchestration was **NOT EXECUTED** locally; all runtime verification used disposable PostgreSQL 18.4 via `run_parity.py`.
