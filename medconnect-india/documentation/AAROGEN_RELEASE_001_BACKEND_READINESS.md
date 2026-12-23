# RELEASE-001 · API and data readiness

**PARTIAL. Synthetic software evidence only.** FastAPI 0.1.0 remains authoritative. PostgreSQL 18.4 is the database used for disposable tests. Migration head `0037_clinical_acceptance` is unchanged. The NestJS 0.1.0 integration is a restricted read-only comparison surface.

## Interfaces

Run `python scripts/release001_inventory.py contracts <output-folder>` in the backend dependency environment. It clears inherited service settings, supplies ephemeral test values and generates contracts without starting a database. The evidence package includes api/api-routes.csv and five OpenAPI documents.

| Contract | Operations |
|---|---:|
| openapi-main.json | 215 |
| openapi-edge.json | 3 |
| openapi-api.json | 212 |
| openapi-sandbox.json | 32 |
| openapi-phr.json | 14 |
| Nest parity, separate CSV entries | GET /api/v1/auth/me and GET /api/v1/health |

Main and mounted API counts overlap. The booking and PHR fixtures are test surfaces. Never infer a public allowlist from the CSV. No new external login or clinical API was added. Schema generation checked duplicate operation IDs per owner and excluded generated secret values.

## Evidence

- scripts/staging_preflight.py --allow-testing with ENVIRONMENT=testing confirmed strict YAML and a single head. The parity harness creates and stops isolated databases. GATEWAY-002 exercised head to 0028_android_006 to head. LAB-002 exercised 0020_branch_sandbox_schema to 0023_booking_publication, archived fixtures and upgrade to head. AUTH-004 uses the historical 0019_numeric_health_ids lineage. Preserve the distinction when comparing results.
- backend/app/integration.py additionally checks required clinical relations and the cross-branch safety control. Integration coverage includes role separation, RLS enforcement, tenant context reset, policy replay, worker access, health, readiness and recovery. The packaged browser path used Nginx, FastAPI and a separate Nest reader. Readiness checked the database, request ID and cache prevention. Invalid host and internal routes were rejected. The rate limit produced 429.
- AUTH-004, Nest parity, administrative Chromium, consent, PHR vault, LAB-002, clinical controls and gateway suites are enumerated in the [test report](AAROGEN_RELEASE_001_TEST_REPORT.md). Specific paths include backend/tests/test_backend_integration_001.py, test_admin_001.py, run_admin001_chromium.py, android006_acceptance.py, clinical005_acceptance.py, clinical_acceptance001.py and gateway002_acceptance.py. Coverage includes privacy request decisions, consent revocation, report integrity, scoped evidence, history, holds and separation of professional authority.
- backend/tests/run_staging001_acceptance.py confirmed synthetic workflow, security, recovery, backup and restore. One run measured 0.72 s backup, 2.99 s restore, four ledger entries and zero unbalanced entries. Desktop tests used three independent refund actors and verified settlement and balanced journals. No live funds or external processor were used.
- python -m pip check exited 0. Direct Python requirements matched installed versions. The dependency inventory does not guarantee complete transitive provenance. A local redis-server executable was unavailable, so its live process test skipped.

## Release boundary

Actual staging and production startup stay blocked. Keep the independent signing, privacy, infrastructure, clinical, recovery and provider decisions in [release gates](AAROGEN_RELEASE_001_RELEASE_GATES.md). Laboratory-approved controls, frequency, thresholds, disposition rules and sign-off have not been supplied. No clinical defaults were inferred from test fixtures. No existing database was upgraded, restored over or seeded. Synthetic recovery measurements cannot be used as production recovery commitments.
