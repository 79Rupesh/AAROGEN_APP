# Development environment

## Prerequisites

- Docker Desktop / Docker Compose for PostgreSQL, backend, frontend and Nginx.
- Node 20 for the deployment-compatible frontend workflow (Node 24.19.0 was used only for the audited local build).
- Python 3.12 for backend work.
- PostgreSQL 16 when working without Docker.

## First run

```powershell
Copy-Item .env.example .env
docker compose -f infrastructure/docker/docker-compose.dev.yml up --build
```

Do not commit `.env`, generated TLS keys, report data, database volumes, private signing keys, OTP peppers, or real patient information.

## Local checks

```powershell
Set-Location frontend
npm ci
npm run build

Set-Location ..\backend
python -m pytest -q
```

The API documentation is exposed by the backend at `/api/v1/docs` when the application is running. The frontend uses `NEXT_PUBLIC_API_URL` (default `http://127.0.0.1:8000/api/v1`) and sends cookie credentials plus CSRF headers through `src/lib/api.ts`.

## Where to make changes

| Need | Primary location |
|---|---|
| API endpoints | `backend/app/api/v1/` |
| Business services | `backend/app/services/` |
| Database models | `backend/app/models/` |
| Schema migrations / RLS | `backend/alembic/versions/` |
| Shared frontend components | `frontend/src/components/` |
| Role portals and pages | `frontend/src/app/` |
| Typed API/CSRF client | `frontend/src/lib/api.ts` |
| Analyzer and printer integration | `lab-gateway/` |
| Deployment | `infrastructure/docker/` |

## Change discipline

1. Read the existing model, API schema, route, service, UI consumer and tests before changing a feature.
2. Add an Alembic migration for schema changes; never modify an applied migration.
3. Preserve RLS and role checks in every tenant-owned API path.
4. Add or update tests for authorization, tenancy and clinical state changes.
5. Run the checks above and document any intentionally unavailable integration honestly in the UI and release notes.

