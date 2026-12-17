# AAROGEN ADMIN-001 AUDIT

Date: 2026-12-15 · Scope: Central Platform Administration · Production: **BLOCKED**

- **Existing State:** `users.is_platform_admin` existed without a dedicated `/api/v1/admin/*` router, granular capability table, verification workflow tables, or `/admin/*` frontend portal.
- **Implemented (`0031_admin_001`, `admin_access.py`, `admin.py`, `AdminPortal.tsx`):**
  - Granular capabilities (`admin_role_grants` with `user_id <> granted_by`).
  - Mandatory 15-minute TOTP MFA verification (`assurance()`).
  - Independent laboratory (`admin_lab_verifications`) and doctor (`admin_doctor_verifications`) verification (`reviewed_by <> submitted_by`).
  - User account suspension (with immediate `user_sessions` revocation), support tickets (`admin_support_tickets`), privacy governance (`admin_privacy_requests`), immutable audit log (`admin_audit_logs`), formula-safe CSV export, and `/admin/*` React/Vite portal.
