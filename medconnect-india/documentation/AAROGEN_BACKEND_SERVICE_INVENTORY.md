# AAROGEN BACKEND SERVICE INVENTORY

| Service ID | Technology | Source Path | Network / Exposure | Data Store / Role | Production Status |
| --- | --- | --- | --- | --- | --- |
| `fastapi-clinical` | Python / FastAPI | `backend/app/main.py` | Internal `backend:8000` behind Nginx `/api/` | PostgreSQL (`medconnect_app_user`, `NOBYPASSRLS`) + optional Redis | Authoritative writer (staging verified; prod **BLOCKED**) |
| `nest-parity` | Node.js / NestJS / Prisma | `backend-nest/src/app.ts` | Internal `backend-nest:4000` (`/nest-health` in staging) | PostgreSQL (`aarogen_auth_reader`, read-only) | Read-only compatibility layer |
| `booking-sandbox` | Python / FastAPI | `backend/app/booking/app.py` | Test harness only (`/lab-booking`) | PostgreSQL `booking_sandbox`, `gateway_test`, `mobile_notice` | **TEST ONLY** (never mounted in `main.py`) |
| `phr-vault-sandbox` | Python / FastAPI | `backend/app/phr/app.py` | Test harness only | PostgreSQL `phr_sandbox` + `Vault` / `ManagedKMS` | **TEST ONLY** (never mounted in `main.py`) |
| `branch-sandbox` | Python / FastAPI | `backend/app/branch_sandbox/app.py` | Test harness only | PostgreSQL `branch_sandbox` | **TEST ONLY** (never mounted in `main.py`) |
| `lab-gateway` | Python | `lab-gateway/main.py` | On-prem lab workstation -> staging HTTP | Encrypted SQLite buffer (`buffer/sqlite_buffer.py`) | **TEST ONLY** (physical hardware **BLOCKED**) |
| `web-nextjs` | Next.js 15 | `frontend/` | Internal `frontend:3000` behind Nginx `/` | Consumes `/api/v1` same-origin | Staging Docker target |
| `web-vite` | React + TS + Vite | `frontend-vite/` | Vite dev/preview (`Patient`, `Doctor`, `Lab` portals) | Consumes `/api/v1` | Staging web client |
| `android-app` | Flutter / Dart | `apps/android/` | `com.aarogen.health` (`0.9.2+11`) | `FlutterSecureStorage` + `api_client.dart` | Debug APK (`AAROGEN-ANDROID-007-FIX-02-debug.apk`) |
| `desktop-app` | Tauri / Rust / React | `apps/desktop/` | Windows `0.3.0` (`AAROGEN_TEST_PORT`) | Windows DPAPI + `Zeroizing<String>` | Unsigned **TEST ONLY** (`AAROGEN-GATEWAY-002-DESKTOP.exe`) |
| `postgres` | PostgreSQL 16 (Docker) / 18.4 (Windows test) | `infrastructure/docker/postgres/` | `internal_db_net` only | `medconnect_migrator` / `medconnect_app_user` / `aarogen_auth_reader` | Isolated disposable/staging only |
| `redis` | Redis 7 Alpine | `infrastructure/docker/docker-compose.staging.yml` | `internal_db_net` only | Rate-limit counters (`rl:*`) | Staging compose defined; live daemon not run on Windows host |
| `nginx-edge` | Nginx 1.27 Alpine | `infrastructure/docker/nginx/` | Host ports `80` -> `443` TLS 1.2/1.3 | Reverse proxy + rate limiting + `X-Request-ID` | Config verified; `nginx` binary not installed on Windows host |
