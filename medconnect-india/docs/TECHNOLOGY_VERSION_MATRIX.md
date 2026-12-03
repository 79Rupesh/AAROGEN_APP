# Technology version and compatibility matrix

| Area | Declared | Observed during audit | Compatibility result |
|---|---|---|---|
| Node.js | Docker image: Node 20 | Host: Node 24.19.0 | Frontend production build passed on host. Use Node 20 in Docker/CI until Node 24 is explicitly supported and tested. |
| npm | not pinned | 11.17.0 | Lockfile v3 is present. Prefer `npm ci`. |
| Next.js | `^15.1.7` | 15.5.29 | Build passed. Lockfile determines current installed version. |
| React / React DOM | `^19.0.0` | 19.3.1 / 19.3.1 | Build passed. |
| TypeScript | `^5.7.3` | 5.9.3 | Type validation passed as part of the Next build. |
| Tailwind CSS | `^3.4.17` | 3.4.19 | Active and build-compatible. |
| Python | Docker image: 3.12 | Host environment differs | Backend test suite passed. Production should use the image/runtime stated by deployment config. |
| FastAPI | `>=0.115.0` | 0.142.4 | Backend suite passed. Upper bound is currently not declared. |
| Pydantic | `>=2.10.0` | 2.13.4 | Backend suite passed. |
| SQLAlchemy | `>=2.0.36` | 2.0.51 | Backend suite passed. |
| Alembic | `>=1.14.0` | 1.20.1 | Migrations are present; run against a disposable PostgreSQL 16 instance in CI. |
| PostgreSQL | Compose: 16 | not started during audit | Schema and RLS behavior are covered by repository tests; actual container startup is a deployment verification step. |

## Verification performed

- `npm run build` completed successfully (compile and TypeScript validation).
- `python -m pytest -q` completed successfully.
- `python -m pytest --collect-only -q` found **71 tests** across clinical workflows, crypto, identity/OTP, consent, RLS, gateway, QC, reports, auth, and audit controls.

## Environment rule

Do not treat the host interpreter or globally installed Python packages as a release artifact. Build with the documented container/runtime versions and produce pinned Python dependencies before production deployment.

