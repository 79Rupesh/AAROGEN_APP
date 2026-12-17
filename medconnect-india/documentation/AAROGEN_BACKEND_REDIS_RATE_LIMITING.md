# AAROGEN BACKEND REDIS & DISTRIBUTED RATE LIMITING

## 1. Implementation (`backend/app/core/rate_limit.py`)

- **Redis Primary Path:** Uses atomic RESP2 `MULTI / INCR / EXPIRE NX / TTL / EXEC` over TLS (`rediss://`) or TCP (`redis://`).
- **Outage Policy:**
  - `fail_closed_on_redis_outage=True`: Denies requests (`backend="redis-fail-closed"`) when Redis is unreachable.
  - `fail_closed_on_redis_outage=False` with DB session: Falls back to PostgreSQL `ip_rate_limits` table (`backend="postgres"`).
- **Readiness Probe:** Added `check_redis_health()` (`PING`) invoked by `/api/v1/ready` whenever `REDIS_URL` is configured.
- **Staging Topology:** Added `redis:7-alpine` with `requirepass`, `no-new-privileges:true`, `cap_drop: ALL`, and `internal_db_net` isolation in `infrastructure/docker/docker-compose.staging.yml`.
