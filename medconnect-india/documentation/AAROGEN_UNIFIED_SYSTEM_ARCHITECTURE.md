# AAROGEN UNIFIED SYSTEM ARCHITECTURE

## 1. Staging Topology

```
[Web / Android / Desktop / Lab Gateway]
                  │ HTTPS (TLS 1.2 / 1.3) + X-Request-ID
                  ▼
      [Nginx Edge Reverse Proxy]  (nginx.staging.conf)
       ├── /api/v1/auth/*  (5 req/s rate limit) ──▶ [FastAPI :8000]
       ├── /api/v1/ready   (DB + Redis probe)   ──▶ [FastAPI :8000]
       ├── /api/*          (30 req/s rate limit)──▶ [FastAPI :8000]
       ├── /nest-health    (read-only parity)   ──▶ [NestJS :4000]
       └── /*              (Web UI)             ──▶ [Frontend :3000]
                                                       │
                  ┌────────────────────────────────────┴──────────────────────┐
                  ▼ (internal_db_net - no public exposure)                    ▼
     [PostgreSQL (FORCE RLS)]                                          [Redis 7 Alpine]
      - medconnect_migrator (migrations only)                           - rl:* rate limits
      - medconnect_app_user (NOBYPASSRLS runtime)
      - aarogen_auth_reader (NestJS read-only)
```

## 2. Authoritative Writer & Sandbox Isolation

- **Single Clinical Writer:** `backend/app/main.py` (FastAPI) is the sole authoritative clinical writer. `backend-nest` operates strictly read-only (`aarogen_auth_reader`).
- **Sandbox Isolation:** `backend/app/booking/`, `backend/app/phr/`, and `backend/app/branch_sandbox/` are isolated test/staging modules and are never mounted into `backend/app/main.py`.
- **Correlation & Security Headers:** Nginx assigns `$request_id` (`X-Request-ID`), FastAPI `SafeLoggingMiddleware` validates and preserves `X-Request-ID` (replacing malformed values with UUID4), strips PII from access logs, and enforces `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, and `X-Frame-Options: DENY`.
