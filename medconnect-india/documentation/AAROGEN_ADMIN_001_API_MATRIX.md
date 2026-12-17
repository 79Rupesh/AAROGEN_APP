# AAROGEN ADMIN-001 API MATRIX

| Endpoint | Method | Required Capability |
| --- | --- | --- |
| `/api/v1/admin/overview` | `GET` | `PLATFORM_OVERVIEW` |
| `/api/v1/admin/laboratories/applications` | `GET` / `POST` | `LAB_VERIFICATION` (GET) / Auth user (POST) |
| `/api/v1/admin/laboratories/applications/{id}/decide` | `POST` | `LAB_VERIFICATION` |
| `/api/v1/admin/doctors/applications` | `GET` / `POST` | `DOCTOR_VERIFICATION` (GET) / Auth user (POST) |
| `/api/v1/admin/doctors/applications/{id}/decide` | `POST` | `DOCTOR_VERIFICATION` |
| `/api/v1/admin/users` | `GET` | `USER_MANAGEMENT` |
| `/api/v1/admin/users/{id}/status` | `POST` | `USER_MANAGEMENT` |
| `/api/v1/admin/finance/overview` | `GET` | `FINANCE_OVERSIGHT` |
| `/api/v1/admin/support/tickets` | `GET` / `POST` | `SUPPORT_OPERATIONS` (GET) / Auth user (POST) |
| `/api/v1/admin/support/tickets/{id}/resolve` | `POST` | `SUPPORT_OPERATIONS` |
| `/api/v1/admin/privacy/requests` | `GET` / `POST` | `PRIVACY_GOVERNANCE` (GET) / Auth user (POST) |
| `/api/v1/admin/privacy/requests/{id}/decide` | `POST` | `PRIVACY_GOVERNANCE` |
| `/api/v1/admin/security/events` | `GET` | `SECURITY_OPERATIONS` |
| `/api/v1/admin/audit` | `GET` | `AUDIT_REVIEW` |
| `/api/v1/admin/system/health` | `GET` | `SYSTEM_HEALTH` |
| `/api/v1/admin/export/summary.csv` | `GET` | `AUDIT_REVIEW` |
