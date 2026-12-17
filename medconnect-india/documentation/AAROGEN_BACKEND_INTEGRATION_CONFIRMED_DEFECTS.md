# AAROGEN BACKEND INTEGRATION CONFIRMED DEFECTS

14 December 2026 · TEST ONLY · Production BLOCKED

## Reproduction and remediation

Line numbers refer to the audited input. Function names identify the corresponding edited code. All commands are local, using a new test project or disposable cluster.

| Severity | Location and reproduction | Observed behavior | Expected behavior and change | Evidence |
| --- | --- | --- | --- | --- |
| High | `infrastructure/docker/docker-compose.staging.yml` postgres image and volume | 16-alpine diverged from the 18.4 test target. No proven PG16 defect | 18.4-bookworm and a new mount at /var/lib/postgresql. Avoid reuse of 16 data | Local 18.4 rehearsal. Image runtime still gated |
| High | Same file, backend-nest build context. Check for Dockerfile | No Dockerfile | New `backend-nest/Dockerfile`, Node 24, npm ci, Prisma and two-stage runtime with non-root user | npm run build passed. Image pending |
| High | `backend-nest/src/main.ts` 3–7 and `database.ts` 12 | Supplied PORT and DATABASE_URL ignored, local-only listener | NEST_PORT, NEST_DATABASE_URL, validated NEST_HOST with explicit isolated mode | Nest readiness and parity tests |
| High | `infrastructure/docker/postgres/init-db.sh` after both ALTER ROLE statements | Missing reader, notification worker and DB-level schema creation privilege for migrator | Additional isolated init SQL, explicit reader columns and procedure grants after Alembic | integration_fix and disposable role rehearsal |
| High | `backend/app/core/config.py` validate_production_guards and Compose backend | staging rejected mock SMS correctly | Separate TEST_ONLY testing profile, explicit provider and DB checks, secure cookies | Negative settings tests. Production guard retained |
| High | `backend/entrypoint.sh` migration branch | Runtime inherited migration DSN | Staging uses a separate advisory-locked job. Legacy entrypoint also unsets DSN before exec | integration_migrate and runtime validation |
| High | `backend/app/main.py` create_app, `api/v1/router.py` | Production exclusions correct. No coordinated sandbox entry point | Separate integration factory dispatches existing applications. No production sandbox mount | HTTP and route checks |
| High | `infrastructure/docker/nginx/nginx.staging.conf` listen, proxy headers, rate and CSP | Wildcard host exposure, unauthenticated health alias, forwarded header chain, default throttling status, eval policy | Loopback publication, host checks, local health, replacement headers, 429, split portal policy | See Nginx evidence |
| Medium | Compose frontend and `frontend/Dockerfile` | Only Next targeted, Vite coverage incorrectly implied | Separate Vite container and portal listeners. No equivalence claim | Build and HTTP evidence tracked separately |
| High | `apps/desktop/src-tauri/src/api.rs` origin and Api::new, `lab-gateway/aarogen_gateway/delivery.py` Worker | HTTP-only local test scope | Fixed HTTPS origin, ephemeral test CA, no redirect, no downgrade | Rust and integrated desktop tests |
| Medium | `backend/tests/lab002_browser.py` service loop, `frontend/e2e/lab002-browser.mjs` signIn | Shell 200 accepted as readiness. Historical timeout not deterministic | Vite warmup, transform probes, DOM and actionable form markers | Unmodified baseline 10 passed. See failure report |
| High | `backend/tests/test_backend_integration_001.py` backup helper | Only counts, no ACLs, DSNs visible in child arguments | Password via subprocess environment, separate full replay checks including report versions and signature | See restore evidence |
| Medium | `backend/app/core/rate_limit.py` redis_atomic_incr, check_redis_health | Each read timed separately, unbounded drain | Bound the whole exchange and reject unsupported protocols | Deadline test separate from live Redis |
| Medium | Git-root and nested `.github/workflows/security.yml` setup-node | Node 22 below Nest engine range | Node 24. Existing medconnect-india prefix matches Git root | Local Node 24.19.0. No hosted action triggered |
