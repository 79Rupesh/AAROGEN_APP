# AAROGEN CONCURRENCY AND LOAD REPORT

- **PostgreSQL Pool-Reuse Isolation (`test_rls_force_enabled_and_pool_reuse_does_not_leak_tenant_context`):** Verified sequential transactions on pooled SQLAlchemy sessions purge `app.current_tenant_id` on commit.
- **NestJS Concurrent Reader Pool Isolation (`--auth004`):** Verified two pooled `aarogen_auth_reader` connections clear tenant context after concurrent commits and a rollback.
- **Distributed Rate Limiting:** Verified atomic Redis RESP2 `MULTI/INCR/EXPIRE/TTL/EXEC` implementation and PostgreSQL `ON CONFLICT DO UPDATE` fallback.
- **Note:** Full multi-node containerized load testing (Nginx + Redis + Gunicorn/Uvicorn workers) was **NOT EXECUTED** because Docker and Nginx are unavailable on this Windows host.
