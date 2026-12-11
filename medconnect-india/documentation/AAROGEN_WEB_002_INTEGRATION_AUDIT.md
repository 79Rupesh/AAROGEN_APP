# AAROGEN — WEB-002-INTEGRATION Audit

## 1. Scope & Starting State
- Inspected `backend/app/phr/`, `backend/app/api/v1/router.py`, `backend/app/api/v1/patients.py`, `backend-nest/test/run_parity.py`, `frontend/src/lib/crypto.ts`, and `frontend-vite/`.
- **Preserved Assets:** `WEB-001`, `WEB-002`, `WEB-002-VERIFY`, Next.js `frontend/`, production DB schema, and Doctor/Lab portals remain untouched.

## 2. Key Findings
- **PHR-001 & VAULT-002 Routing:** `backend/app/phr/` (`app.py`, `documents.py`) remains standalone/sandboxed and is NOT mounted in `backend/app/api/v1/router.py`. Mounting it into production requires approved cutover, Alembic migration of `phr_sandbox` tables, and live KMS/S3/clamav configuration.
- **Browser X25519 Cryptography:** Ported the exact `frontend/src/lib/crypto.ts` protocol (`@noble/curves` X25519 + Ed25519, `@noble/hashes` HKDF-SHA256 `salt=zeros(32)` `info="medconnect-dek-encapsulation"`, WebCrypto AES-256-GCM, and SHA-256 PDF digest verification) into `frontend-vite/src/lib/crypto/reportCrypto.ts` and `EncryptedReportViewerModal.tsx`.
- **PostgreSQL Test Runner (`run_parity.py --vault002`):** Inspected lines 46-52 of `backend-nest/test/run_parity.py`. `C:\Program Files\PostgreSQL\18` in this environment contains only `data/` without `pg_ctl.exe` / `initdb.exe` server utilities, causing `shutil.which("pg_ctl")` to fail.
