# PERFORMANCE-002 | Redis and caching

**Configuration present · adapter implemented · live service BLOCKED · synthetic outage tests PASS.** No usable redis-server, WSL runtime or Docker Desktop engine was found. A Docker client on D failed to reach the local Desktop named pipe. The selected Docker and data directories contained no functioning installation. No service installation, restart, license decision, remote connection or credential change was attempted for this run.

|Capability|Evidence or gate|
|---|---|
|Configuration|infrastructure/docker/docker-compose.staging.yml specifies redis:7.4-alpine on a private network with required authentication, health check, AOF and a 256M container limit. This limit alone does not establish a safe Redis memory policy.|
|Client|backend/app/core/rate_limit.py opens a bounded RESP connection per operation, authenticates as configured, executes the atomic counter sequence and closes it. No connection pool or shared clinical cache was added.|
|Failure|backend/tests/integration_redis.py tests a stalled exchange, loss of a loopback socket twice and HTTP 429 on a protected action during outage. The new socket closes after reading the request. Fail-closed behavior passed in integration.|
|Runtime|Two tests skipped. Real authentication, shared counters, scoped expiry and invalidation, 32 MiB noeviction policy, persisted counter restart and recovery require an isolated local Redis binary. Real latency, memory under pressure, failover and sustained reuse remain open.|

## Reproduction and cache policy

On approved staging with Redis 7+ available locally, run python -u backend-nest/test/run_parity.py --backend-integration in the prepared testing shell. Require both real Redis tests to execute with zero skips. Tests use a fresh local port, credentials and temporary directory. Do not point them at a shared Redis database. Keep the existing critical-path denial behavior when a required dependency fails.

Directory, public branch information, approved public test metadata and non-sensitive build metadata remain possible read candidates. First separate private responses and design keys by public scope, locale and revision. Invalidate on directory, branch, price, publication or availability changes and test tenant collisions and revocation before enabling caching. No hit ratio exists for unimplemented caches. Never share patient data, report content, consent, authorization, session, QC, ledger or clinical decisions. Rate-limit counters are distinct from response caching.
