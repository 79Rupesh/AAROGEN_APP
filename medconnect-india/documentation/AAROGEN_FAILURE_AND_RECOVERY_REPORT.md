# AAROGEN FAILURE AND RECOVERY REPORT

## 1. Verified Failure Modes

1. **Redis Unreachable (`/api/v1/ready`):** Returns HTTP `503` with `status="degraded"`, `redis_configured=true`, `redis_connected=false`.
2. **Redis Outage Rate Limiter (`backend/app/core/rate_limit.py`):**
   - `fail_closed_on_redis_outage=True` returns `allowed=False`, `backend="redis-fail-closed"`.
   - `fail_closed_on_redis_outage=False` with DB session falls back cleanly to PostgreSQL `ip_rate_limits` (`backend="postgres"`).
3. **Malformed `X-Request-ID` Header:** Replaced with a fresh UUID4 by `SafeLoggingMiddleware`.
4. **PostgreSQL Unavailable (NestJS Parity):** Protected route returns HTTP `503` fail-closed (`AUTH_DENIED`).
5. **Gateway Local Queue Recovery (`lab-gateway`):** 6/6 tests passed covering restart corruption limits, interrupted ack revocation recovery, and I/O rollback.
