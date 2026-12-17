# AAROGEN ADMIN-001 PERMISSION MATRIX

| Capability (`admin_role_grants`) | Endpoints | Segregation / Guard |
| --- | --- | --- |
| `PLATFORM_OVERVIEW` | `GET /admin/overview` | `is_platform_admin` + 15-min MFA |
| `LAB_VERIFICATION` | `GET /admin/laboratories/applications`, `POST .../decide` | `reviewed_by <> submitted_by` |
| `DOCTOR_VERIFICATION` | `GET /admin/doctors/applications`, `POST .../decide` | `reviewed_by <> submitted_by` |
| `USER_MANAGEMENT` | `GET /admin/users`, `POST /admin/users/{id}/status` | `target_user_id <> actor.id`; revokes sessions |
| `FINANCE_OVERSIGHT` | `GET /admin/finance/overview` | Read-only aggregates only |
| `SUPPORT_OPERATIONS` | `GET /admin/support/tickets`, `POST .../resolve` | Minimum-necessary metadata |
| `PRIVACY_GOVERNANCE` | `GET /admin/privacy/requests`, `POST .../decide` | `reviewed_by <> subject_user_id` |
| `SECURITY_OPERATIONS` | `GET /admin/security/events` | Allowlisted security events only |
| `AUDIT_REVIEW` | `GET /admin/audit`, `GET /admin/export/summary.csv` | Immutable log + CSV formula escape |
| `SYSTEM_HEALTH` | `GET /admin/system/health` | Honest blocked status for WSL/Docker/Redis |
