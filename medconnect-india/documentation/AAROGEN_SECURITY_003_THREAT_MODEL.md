# AAROGEN — SECURITY-003 Infrastructure Threat Model

## Infrastructure Trust Boundaries
1. **Public Ingress -> WAF / Nginx TLS Edge:** Terminates TLS 1.2/1.3, enforces `Host` allowlist, rate limits (`/api/v1/auth/` `5r/s`, `/api/v1/` `40r/s`), security headers, and `client_max_body_size 15m`.
2. **Nginx Edge -> FastAPI / NestJS / Web Portals (Private Service Net):** FastAPI (`medconnect_app_user`, `NOBYPASSRLS`) is the sole clinical/financial writer; NestJS (`aarogen_auth_reader`) is read-only.
3. **Application Services -> PostgreSQL 18.4 & Redis (Private Data Net):** Neither PostgreSQL nor Redis is bound to public interfaces; `medconnect_migrator` is isolated to migration jobs only (`backend` runtime credentials removed from `docker-compose.yml`).
4. **CI/CD (`GitHub Actions`) -> Source & Artifacts:** Least-privilege `contents: read`, `persist-credentials: false`, manual `staging-approval` environment gate before any deployment.
5. **External Providers & KMS / Object Storage / Signing:** Isolated behind synthetic adapters (`BLOCKED` pending `PRODUCTION-001`).
