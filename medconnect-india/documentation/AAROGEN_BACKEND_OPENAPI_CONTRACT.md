# AAROGEN BACKEND OPENAPI CONTRACT

## 1. Authoritative Mounted Routers (`backend/app/api/v1/router.py`)

Mounted under `/api/v1` on `backend/app/main.py`:
- `/health` & `/ready` (`health.py`)
- `/auth` (`auth.py`)
- `/patients` (`patients.py`)
- `/laboratories` (`laboratories.py`)
- `/diagnostics` (`diagnostics.py`)
- `/clinical-entries` (`clinical_entries.py`)
- `/clinical` (`clinical_004.py`)
- `/doctors` (`doctors.py`)
- `/consent` (`consent.py`)
- `/billing` (`billing.py`)
- `/inventory` (`inventory.py`)
- `/qc` (`qc.py`)
- `/resources` (`resources.py`)

## 2. Production Docs & Sandbox Exclusion

- When `ENVIRONMENT=production`, FastAPI disables `/api/v1/openapi.json`, `/api/v1/docs`, and `/api/v1/redoc` (`expose_docs = settings.ENVIRONMENT != "production"`).
- Sandbox prefixes (`/lab-booking`, `/phr`, `/branch-sandbox`, `/sandbox`) are explicitly excluded from `backend/app/main.py` and verified by automated route inspection.
