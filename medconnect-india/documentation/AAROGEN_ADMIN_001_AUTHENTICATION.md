# AAROGEN ADMIN-001 AUTHENTICATION

- Reuses existing FastAPI session (`user_sessions`) + `get_current_user` + `assurance()` (`backend/app/api/doctor_access.py`).
- Every `/api/v1/admin/*` protected endpoint requires: `user.is_active`, `user.is_platform_admin`, active `user_mfa_factors`, `MFA_VERIFIED` audit event in the current `session_id` within 15 minutes, and an active row in `admin_role_grants`.
- Denials are persisted to `admin_audit_logs` (`ADMIN_MFA_DENIED`, `ADMIN_CAPABILITY_DENIED`) with `403` and `X-Aarogen-Step-Up: required`.
