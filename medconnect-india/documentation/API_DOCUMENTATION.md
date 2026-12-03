# MedConnect India — API Documentation (v1)

Base URL: `/api/v1`

## Health & Diagnostics
- `GET /health` — Service uptime, version, and live PostgreSQL connectivity probe.

## Authentication & Sessions
- `POST /auth/register` — Register a new user account.
- `POST /auth/login` — Authenticate with email and password. Returns access token and sets secure HttpOnly cookie.
- `POST /auth/refresh` — Rotate refresh token and issue new access token. Detects token replay.
- `POST /auth/logout` — Revoke active session and clear authentication cookies.
- `GET /auth/me` — Retrieve authenticated user profile and active laboratory memberships.
- `POST /auth/password-reset/request` — Initiate password reset (records audit event; returns dev token if no SMTP).
- `POST /auth/password-reset/confirm` — Validate token and update account password.

## Laboratory Administration
- `GET /laboratories` — List laboratories user belongs to (or all if `PLATFORM_ADMIN`).
- `POST /laboratories` — Onboard a new laboratory tenant (`PLATFORM_ADMIN` only).
- `GET /laboratories/{laboratory_id}/members` — List laboratory staff (`LAB_ADMIN`).
- `POST /laboratories/{laboratory_id}/members` — Add staff member with role (`LAB_ADMIN`).
- `PATCH /laboratories/{laboratory_id}/members/{user_id}` — Update staff role or active state (`LAB_ADMIN`).

## Tenant Resources (RLS Protected)
- `GET /laboratories/{laboratory_id}/resources` — List tenant-owned resources (Enforced by PostgreSQL RLS).
- `POST /laboratories/{laboratory_id}/resources` — Create tenant-owned resource (Enforced by PostgreSQL RLS).
- `GET /laboratories/{laboratory_id}/resources/{resource_id}` — Fetch specific tenant resource.
