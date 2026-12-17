# AAROGEN — PRODUCTION-001 Architecture

**Status:** Staging & Architecture Ready (Production Activation **BLOCKED** pending explicit owner authorization)

## Authoritative System Topology
- **Ingress Tier:** Managed WAF + Nginx (`infrastructure/docker/nginx/nginx.staging.conf`), terminating TLS 1.2/1.3, enforcing `Host` validation, CSP, `no-store`, and rate limiting (`/api/v1/auth/` `5r/s`, `/api/v1/` `40r/s`).
- **Clinical & Financial Core:** FastAPI (`backend/app/main.py`) with `medconnect_app_user` (`NOBYPASSRLS`) and `FORCE ROW LEVEL SECURITY` on PostgreSQL 18.4 (`0031_admin_001`). TEST ONLY sandbox routes remain excluded from production routers.
- **Read-Only Parity Layer:** NestJS + Prisma (`backend-nest/`) using `aarogen_auth_reader` (`transaction_read_only = on`).
- **Clients:** React/Vite (`frontend-vite`), Next.js (`frontend`), Flutter Android (`apps/android`, `0.10.1+13` universal + per-ABI), Tauri 2 Desktop (`apps/desktop`, `0.4.1`), Laboratory Gateway (`lab-gateway`).
