# AAROGEN — SECURITY-002 Audit

**Status:** VERIFIED WITH LIMITATIONS
**Date:** 2026-12-15

## Scope Audited
- **Backend (`backend/app/`):** FastAPI `main.py` security middleware (`SafeLoggingMiddleware`, `TrustedHostMiddleware`, CORS, `cache-control: no-store` on `/api/v1/*`, docs disabled in `production`), Argon2id auth, JWT/opaque refresh rotation, TOTP MFA, `admin_access.py`, `finance.py`, PHR/Vault sandbox isolation.
- **NestJS (`backend-nest/`):** Read-only compatibility layer (`32 passed, 0 failed` parity).
- **Web (`frontend-vite/`, `frontend/`):** X25519/AES-GCM/Ed25519/SHA-256 browser crypto, HttpOnly cookie + CSRF handling, `npm audit --omit=dev` (0 vulnerabilities).
- **Android (`apps/android/`):** `0.10.0+12`, `SecurityIntegrityPolicy`, `PinnedHttpClient` SPKI SHA-256 pinning, Android Keystore, `PatientFinanceView` (`finance_screen.dart`).
- **Desktop (`apps/desktop/`):** `0.4.0`, Tauri strict CSP, DPAPI credential protection, `commands.rs` `deny_unknown_fields` allowlisted IPC (`FinanceSummary`, `FinanceLedger` restricted to `OWNER`/`BRANCH_ADMIN`).
- **Gateway (`lab-gateway/`):** Encrypted SQLite outbox with DPAPI key sealing (`6 passed`).

## Observed Limitations & Blockers
- External SAST/SCA tools (`bandit`, `semgrep`, `gitleaks`, `pip-audit`, `cargo-audit`) are not installed (`NOT_FOUND`); `ruff.exe --select S` was executed.
- Docker Engine, WSL, live Redis, physical Android device, physical analyzer/scanner/printer, and production deployment remain **BLOCKED** / **NOT EXECUTED**.
