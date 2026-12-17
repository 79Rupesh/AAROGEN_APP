# AAROGEN REDIS LIVE ACCEPTANCE

14 December 2026 · TEST ONLY · Production BLOCKED

## Redis server acceptance

**BLOCKED** for live Redis. No redis-server executable was found on the host. The Docker Linux engine was unavailable. The authenticated Redis 7.4 service definition, healthcheck and synthetic password interpolation passed Compose validation only. No live PING or multi-process reliability result is claimed.

`backend/app/core/rate_limit.py` bounds the complete Redis exchange, including socket opening, authentication, command pipeline, drain and closure. Only redis and rediss schemes are accepted. The TLS path retains normal certificate checks. The existing counter uses MULTI, INCR, EXPIRE NX, TTL and EXEC. The deployed profile must provide an authenticated internal REDIS_URL. A configured but unreachable store degrades /api/v1/ready. Production fail-closed and PostgreSQL fallback branches remain explicit.

The local run verified unavailable-store readiness 503, sensitive-operation refusal, PostgreSQL fallback and a stalled loopback exchange timeout. `backend/tests/integration_redis.py` uses a real binary when present, random credentials and a temporary directory. Its live case was skipped. Authentication, concurrent counters across actual workers, restart and persistence are still required. The native test run had no Redis URL, so its successful readiness only covers the selected native dependencies.

## BACKEND-INTEGRATION-001-FINAL, 15 December 2026

**BLOCKED** for live Redis. The existing preflight found no redis-server on PATH or in the checked Anaconda tools and no Linux engine. No unauthenticated substitute was started. The expanded host --backend-integration run returned 40 passed, 1 skipped and 6 warnings in 149.52 seconds. The skip was the real authenticated Redis fixture. The stalled exchange deadline, unavailable-store readiness, actual PostgreSQL fallback, fail-closed decision and an HTTP 429 plus Retry-After through the doctor dependency did execute. The latter used a synthetic actor on a test-only ASGI app and an unavailable local port. The separate Nginx 429 succeeded.

The live fixture in backend/tests/integration_redis.py now coordinates two Python subprocesses and checks twelve atomic increments, the allowed count, the protected doctor limit through ASGI, authenticated PING, incorrect credentials, process interruption, a PostgreSQL rollback, fail-closed access and persisted counter recovery. It uses a temporary loopback Redis 7+ executable, not a configured external database. This remains **NOT EXECUTED** until the real executable is present. Re-run python -u backend-nest/test/run_parity.py --backend-integration with the isolated host tools. A container deployment still needs a distinct restart test inside its protected network. Do not publish a Redis port.
