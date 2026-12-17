# AAROGEN — SECURITY-002 API Security

- **Security Headers & Cache Control (`backend/app/main.py`):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, HSTS in `production`/`staging`, and `Cache-Control: no-store` on all `/api/v1/*` responses.
- **Host & Origin Controls:** `TrustedHostMiddleware` (when `ALLOWED_HOSTS` is configured without `*`), strict CORS methods/headers.
- **Docs Exposure:** OpenAPI/Swagger/ReDoc disabled when `ENVIRONMENT == "production"`.
- **Authoritative Server Enforcement:** Client-supplied `laboratory_id`, `branch_id`, roles, or totals never bypass `TenantContext`, `admin_access.py`, or `finance.py` server validation.
