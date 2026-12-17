# AAROGEN SECURITY-001 — Authentication, API & Database Security

## Authentication (`AAROGEN_AUTH_SECURITY`)
- **Password Storage:** Argon2id (`time_cost=2`, `memory_cost=65536`, `parallelism=4`) with `password_needs_rehash()` in `backend/app/core/security.py`.
- **Tokens & Sessions:** Short-lived HS256 JWT access tokens (`sub`, `iat`, `exp`, `type`, `jti`), opaque 32-byte URL-safe refresh tokens stored as SHA-256 hashes in `user_sessions`, atomic refresh rotation, session revocation, and `X-CSRF-Token` validation on cookie refresh.
- **Remaining Gap:** TOTP/WebAuthn MFA for privileged accounts (`System Admin`, `Lab Owner`, `Branch Admin`, `Doctor`, `Pathologist`) is not yet implemented and remains tracked as open work.

## API Security (`AAROGEN_API_SECURITY`)
- **Headers & Host Validation:** `SafeLoggingMiddleware` enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(), microphone=(), camera=()`, `Cache-Control: no-store` on `/api/v1/*`, and `Strict-Transport-Security` in `production`/`staging`. `TrustedHostMiddleware` rejects wildcard `ALLOWED_HOSTS` in `production`/`staging`, and OpenAPI/Swagger/ReDoc are disabled in `production`.
- **Rate Limiting:** Nginx `auth_rate_limit` protects `/api/v1/auth/*`, `/api/v1/patients/recovery`, and `/api/v1/patients/otp`; backend `ip_rate_limits` enforces DB-backed limits with `extract_client_ip()` honoring `TRUSTED_PROXIES`. Redis distributed rate limiting (`REDIS_URL`) is prepared in config and pending Redis container deployment.

## Database Security (`AAROGEN_DATABASE_SECURITY`)
- Application connects as `medconnect_app_user` (`NOSUPERUSER`, `NOBYPASSRLS`), separate from `medconnect_migrator`.
- `FORCE ROW LEVEL SECURITY` verified across `public` (`16` tables), `branch_sandbox` (`16` tables), `phr_sandbox`, and `booking_sandbox`.
