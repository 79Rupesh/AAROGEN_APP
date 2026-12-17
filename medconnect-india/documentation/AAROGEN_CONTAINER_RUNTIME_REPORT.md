# AAROGEN container runtime report

15 December 2026 · Actual runtime BLOCKED

`infrastructure/docker/docker-compose.staging.yml` rendered successfully using the existing offline Compose 5.8.1 plugin, fresh random process-only settings, an empty environment file and a transient certificate location. No rendered credential values were logged. The renderer exit and configuration assertions were 0. No Docker build, pull, volume creation or container startup was possible. See [installer evidence](AAROGEN_WSL_DOCKER_INSTALLATION.md).

| Service | Static evidence | Container verdict |
| --- | --- | --- |
| postgres | PostgreSQL 18.4, isolated pg18_bifix volume, init jobs and shared network namespace. No published port | BLOCKED |
| migrate | One-time job depends on healthy PostgreSQL | BLOCKED |
| backend | FastAPI writer, TEST_ONLY, healthy Redis and completed migration required | BLOCKED |
| backend-nest | Reader credentials, shared namespace, migration completion dependency | BLOCKED |
| worker | Restricted account, explicit NOTICE_DELIVERY_MODE synthetic, no delivery credentials | BLOCKED |
| redis | Internal data network, authentication, AOF volume cache_bifix and health check. No host mapping | BLOCKED |
| frontend and vite | Portal network, separate images and health requirements | BLOCKED |
| nginx | Only host mappings are 127.0.0.1 ports 18443 and 18444 | BLOCKED |

The config check parsed the JSON result of the following command in memory. PowerShell NUL was passed as the empty environment file. The project name and environment were created in the validation process. Never persist or paste its rendered output.

```text
docker compose --env-file nul -p aarogen_final_<unique> -f infrastructure/docker/docker-compose.staging.yml config --format json
```

On an approved Linux engine, use a fresh isolated project with new credentials and a test-only loopback CA. Build one image at a time. Check actual volume ownership, migration execution, restricted login probes, TLS, real Redis contention and worker evidence first. Then exercise the same Android reservation through Windows, web, gateway, both report versions, revocation, print authorization and restored data. The existing run_parity.py starts a native cluster and host processes. It must not be counted as a container test. A container-specific fixture and client orchestration path is still needed. No production database, analyzer or key may be attached.
