# MedConnect India technology stack audit

**Audit date:** 2026-11-28  
**Scope:** repository source, manifests, lockfile, migrations, Docker Compose, and automated checks. This is an implementation audit, not a claim of production certification.

| Technology | Version observed | Layer | Purpose | Status |
|---|---:|---|---|---|
| Next.js | 15.5.29 installed | Frontend | App Router web portal and production build | Active |
| React / React DOM | 19.3.1 installed | Frontend | UI runtime | Active |
| TypeScript | 5.9.3 installed | Frontend | Typed client code | Active |
| Tailwind CSS | 3.4.19 installed | Frontend | Design system utilities | Active |
| Lucide React | 0.475.0 | Frontend | Accessible application icons | Active |
| `qrcode` | 1.5.4 | Frontend | Patient health-card QR rendering | Active |
| `@noble/curves`, `@noble/hashes` | 2.4.0 | Frontend | Browser-side X25519 / encryption support | Active |
| FastAPI | 0.142.4 installed | API | Versioned REST API and OpenAPI | Active |
| Python | host interpreter; Docker uses 3.12 | Backend | Application runtime | Active |
| Pydantic | 2.13.4 | Backend | Request/response validation | Active |
| SQLAlchemy | 2.0.51 | Backend | Async data model and transaction access | Active |
| Alembic | 1.20.1 | Database | Versioned PostgreSQL migrations | Active |
| PostgreSQL | 16 in Compose | Database | Multi-tenant durable store | Active by deployment config |
| PostgreSQL RLS | PostgreSQL 16 feature | Database | Tenant data isolation | Active in migrations/tests |
| Psycopg | 3.3.9 | Backend | PostgreSQL driver | Active |
| ReportLab | 5.1.0 | Backend | Clinical PDF generation | Active |
| `cryptography` | transitive/runtime dependency | Backend | AES-GCM, X25519, HKDF, Ed25519 | Active in `app/core/crypto.py` |
| Docker / Compose | configured | Operations | Reproducible multi-service deployment | Active |
| Nginx | configured | Edge | TLS termination, reverse proxy, rate limits | Active by deployment config |
| pytest / pytest-asyncio | installed | Backend test | Unit, API, security and isolation tests | Active |
| Playwright | 1.65.1 | Frontend test | E2E test framework dependency | Installed; no committed browser test found |
| SQLite | standard library | Lab gateway | Offline WAL buffer and idempotency queue | Active |

## Architecture verified in source

- **Frontend:** Next.js App Router with role-specific portals, a shared authenticated shell, typed `apiFetch`, CSRF forwarding, cookie credentials, loading/error/unavailable states, and backend-connected lab workflows.
- **Backend:** FastAPI modular monolith. Routes are separated by authentication, laboratories, patients, diagnostics, inventory, QC, consent, doctors, and health. SQLAlchemy models and Alembic migrations own persistence.
- **Security:** Cookie sessions plus CSRF defense, RBAC, PostgreSQL RLS, audit logs, AES-256-GCM, X25519+HKDF capsules, Ed25519 signing, SHA-256 integrity, and blind indexing are implemented and exercised by tests.
- **Integration:** ASTM and HL7 parsing, local SQLite buffering, and ZPL label spooling live in `lab-gateway/`. These are adapter capabilities; a real analyzer is not asserted to be connected.

## Findings

1. `frontend/package.json` uses broad caret ranges, while `package-lock.json` is the reproducibility source. Keep the lockfile committed and use `npm ci` in CI/deployment.
2. Installed `next` is 15.5.29 while `eslint-config-next` declares 15.1.7. The production build succeeds, but these should be aligned in a scheduled, tested dependency-maintenance change.
3. The frontend `lint` script runs `next lint`, which is not the preferred current ESLint invocation for modern Next releases. Replace it only together with an ESLint flat-config validation task.
4. No Redis, Celery, WebSocket server, S3 SDK, Radix UI, shadcn/ui, React Hook Form, Zod, TanStack Query, or Recharts implementation was found. They are not required for the currently implemented workflows.
5. No CI workflow was found. Add CI before a production release so migrations, backend tests, frontend build, dependency audit, and container scanning are repeatable.

