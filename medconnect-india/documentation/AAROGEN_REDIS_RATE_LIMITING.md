# AAROGEN SECURITY-001-FIX — Redis Distributed Rate Limiting

- **Module:** `backend/app/core/rate_limit.py` (`check_rate_limit`, `redis_atomic_incr`).
- **Mechanism:** Pure-Python asyncio RESP2 client executing atomic `MULTI` → `INCR` → `EXPIRE NX` → `TTL` → `EXEC` over `redis://` or `rediss://` (`REDIS_URL`).
- **Outage Behavior:** Configurable `fail_closed_on_redis_outage` (returns `allowed=False`, `backend="redis-fail-closed"`) or falls back to PostgreSQL `ip_rate_limits` when a DB session is supplied.
- **Nginx Edge:** `infrastructure/docker/nginx/nginx.conf` applies `auth_rate_limit` (`5r/s`, `burst=5 nodelay`) to `^/api/v1/(auth/|patients/recovery|patients/otp)` and `api_rate_limit` (`30r/s`) to `/api/`.
- **Verification:** `test_redis_distributed_rate_limiter_atomic_and_fail_closed` verified atomic multi-call counting, TTL `retry_after_seconds`, and fail-closed outage behavior against a live asyncio RESP2 server on `127.0.0.1`. Live Redis container deployment and external DDoS/WAF remain external infrastructure requirements.
