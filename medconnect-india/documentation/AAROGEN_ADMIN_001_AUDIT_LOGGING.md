# AAROGEN ADMIN-001 AUDIT LOGGING

- `admin_audit_logs` (`0031_admin_001`) grants `SELECT, INSERT` only to `medconnect_app_user` (immutable against application updates/deletes).
- Records `actor_id`, `action`, `target_type`, `target_id`, `reason`, `outcome` (`ALLOWED` | `DENIED`), `request_id`, and `created_at`.
- Tested for both allowed administrative actions and MFA/capability denials.
