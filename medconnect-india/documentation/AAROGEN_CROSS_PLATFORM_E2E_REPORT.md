# AAROGEN CROSS-PLATFORM E2E REPORT

## 1. Verified Integration Matrix

- **FastAPI + PostgreSQL 18.4 + NestJS Parity (`--auth004`):** 182 Python passed (32 skipped), 1 clinical diagnostic passed, 32 NestJS parity passed.
- **FastAPI + Migration 0029 + RLS + Pool + Backup/Restore (`--backend-integration`):** 19 passed.
- **Web Vite (`frontend-vite/`):** `tsc --noEmit`, 66 Vitest tests across 16 files, and `vite build` passed.
- **Android (`apps/android/`):** `flutter analyze` (0 issues) and `flutter test` (81 passed, 2 live-only skipped) passed.
- **Desktop (`apps/desktop/`):** `cargo test --offline` (7 Rust security tests passed) and `vitest` (5 frontend tests passed).
- **Lab Gateway (`lab-gateway/`):** 6/6 pytest passed.

## 2. Not Executed / Blocked in This Run

- Live Docker / Nginx container startup (`docker` and `nginx` binaries not installed on host).
- Physical Android device, physical barcode scanner, physical printer, and physical analyzer hardware acceptance.
