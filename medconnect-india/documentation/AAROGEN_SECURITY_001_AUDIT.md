# AAROGEN SECURITY-001 — Complete Security Audit

## Scope Audited
Inspected `backend/`, `backend-nest/`, `frontend/`, `frontend-vite/`, `apps/android/`, `infrastructure/`, and `scripts/`.

## Confirmed Findings & Remediations

| ID | Severity | Component | Finding | Status |
| --- | --- | --- | --- | --- |
| SEC-01 | **HIGH** | `backend/app/main.py` | Swagger/ReDoc/OpenAPI docs were exposed in all environments; defense-in-depth security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`) were only at Nginx edge; `TrustedHostMiddleware` was absent. | **FIXED** (`main.py` + `config.py` `ALLOWED_HOSTS`) |
| SEC-02 | **HIGH** | `apps/android/android/app/build.gradle.kts` | Release build type lacked R8 minification, resource shrinking, and ProGuard keep rules; no SPKI pin/posture validator existed. | **FIXED** (`build.gradle.kts`, `proguard-rules.pro`, `integrity_policy.dart`) |
| SEC-03 | **MEDIUM** | `infrastructure/docker/nginx/nginx.conf` | `auth_rate_limit` only matched `/api/v1/auth/login`, leaving `/api/v1/auth/*` (register, refresh, reset) and `/api/v1/patients/recovery`/`otp` at the higher general API rate. | **FIXED** (regex location covering `auth/`, `patients/recovery`, `patients/otp`) |
| SEC-04 | **MEDIUM** | `infrastructure/docker/docker-compose.yml` | Containers lacked `security_opt: no-new-privileges:true` and `cap_drop: ALL` on `backend`/`frontend`; `postgres:16-alpine` lags PostgreSQL 18.4 test evidence. | **PARTIALLY FIXED** (`no-new-privileges`/`cap_drop` added; PG 18.4 alignment documented) |
| SEC-05 | **MEDIUM** | `backend/app/core/security.py` | Missing `password_needs_rehash()` helper for future Argon2id parameter upgrades. | **FIXED** (`password_needs_rehash` added) |
| SEC-06 | **MEDIUM** | `scripts/export_clean_source.py` | `infrastructure/test_pgdata` and `data/` added to explicit exclusions; automated export hygiene test added. | **FIXED** (`test_security_001_hardening.py`) |
| SEC-07 | **OPEN** | MFA / Redis / Play Integrity | Privileged-role TOTP/WebAuthn MFA, live Redis-backed rate limiting, live SMS/SMTP/KMS/S3/AV, and production TLS SPKI pins require external provider/infra provisioning. | **BLOCKED (External)** |
