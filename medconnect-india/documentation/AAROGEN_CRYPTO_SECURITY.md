# AAROGEN SECURITY-001 — Cryptographic & Infrastructure Security

## Cryptographic Controls
- No custom cryptography was introduced. Existing X25519, AES-256-GCM, Ed25519, SHA-256, PBKDF2-HMAC-SHA256, and Argon2id primitives remain intact.
- Production KMS custody (`VAULT-002` live KMS/S3/AV) remains isolated in `phr_sandbox` until production cutover approval.

## Infrastructure Security (`infrastructure/docker/`)
- `docker-compose.yml`: Added `security_opt: no-new-privileges:true` across `postgres`, `backend`, `frontend`, and `nginx`, plus `cap_drop: ALL` on `backend` and `frontend`. `postgres` and `backend` remain isolated on `internal_db_net` (only `nginx` exposes ports `80`/`443`).
- `nginx.conf`: TLS 1.2/1.3, HSTS, `nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy`, `15M` body limit, non-identifying access log format, and `auth_rate_limit` covering `^/api/v1/(auth/|patients/recovery|patients/otp)`.
- **Open Infrastructure Items:** Live TLS certificates, external WAF/DDoS, Redis container (`REDIS_URL`), PostgreSQL 16 vs 18.4 alignment, and Nginx CSP `'unsafe-inline'` tightening for Vite cutover.
