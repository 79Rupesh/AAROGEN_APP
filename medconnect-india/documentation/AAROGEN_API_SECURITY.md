# AAROGEN SECURITY-001 — API Security

- **Server-Authoritative Identity:** `get_current_user` and `TenantSecurityDependency` derive actor, session, laboratory membership, and permissions exclusively from the database (`user_sessions`, `users`, `laboratories`, `laboratory_memberships`).
- **Response Hardening (`backend/app/main.py`):** `SafeLoggingMiddleware` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(), microphone=(), camera=()`, `Cache-Control: no-store` on `/api/v1/*`, and `Strict-Transport-Security` in `production`/`staging`.
- **Host & Docs Hardening:** `TrustedHostMiddleware` enforces explicit `ALLOWED_HOSTS` in `production`/`staging`; `/docs`, `/redoc`, and `/openapi.json` are disabled when `ENVIRONMENT=production`.
- **Rate Limiting:** Nginx `auth_rate_limit` covers `^/api/v1/(auth/|patients/recovery|patients/otp)`; backend `ip_rate_limits` uses `extract_client_ip()` with `TRUSTED_PROXIES`.
