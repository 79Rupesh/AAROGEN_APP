# AAROGEN OBSERVABILITY AND HEALTHCHECKS

## 1. Probes (`backend/app/api/v1/health.py`)

- `GET /api/v1/health`: Liveness + PostgreSQL `SELECT 1` connectivity check (`200 healthy` | `503 degraded`).
- `GET /api/v1/ready`: Readiness check verifying PostgreSQL and configured Redis (`PING`) (`200 ready` | `503 degraded`).

## 2. Request Correlation & PII-Safe Logging (`backend/app/main.py`)

- `SafeLoggingMiddleware` accepts a sanitized inbound `X-Request-ID` (`^[A-Za-z0-9_-]{1,64}$`) from Nginx or generates a fresh UUID4, returning it in the `X-Request-ID` response header alongside `X-Response-Time-Ms`.
- Access logs record `METHOD /matched/route -> status (duration_ms)` without patient, document, or token identifiers.
