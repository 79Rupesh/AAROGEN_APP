# AAROGEN ADMIN-001 E2E REPORT

Date: 2026-12-15 · Database: Disposable PostgreSQL 18.4 (`0031_admin_001`) · Production: **BLOCKED**

- **Backend E2E (`test_admin_001.py`):**
  1. Unauthenticated (`401`), Patient (`403`), Doctor (`403`), and `is_platform_admin` without active 15-min MFA (`403`) all rejected.
  2. MFA-verified admin loaded `/api/v1/admin/overview` (showing `wsl_status: BLOCKED`, `docker_runtime: BLOCKED`, `live_redis: BLOCKED`).
  3. Independent laboratory verification approved (`APPROVED`); self-submitted lab application rejected (`403`).
  4. Doctor verification (`VERIFIED`) completed with NMC reference.
  5. Support ticket created and resolved (`RESOLVED`); privacy request approved (`APPROVED`).
  6. User suspension revoked active session immediately (`403` on subsequent patient call).
  7. CSV export neutralized formula injection (`'=FormulaLab`) and `admin_audit_logs` recorded every action.
- **Web UI (`financeAdmin001.test.tsx`):** Verified `<ProtectedRoute portal="admin">` redirects non-platform-admins away from `/admin`.
