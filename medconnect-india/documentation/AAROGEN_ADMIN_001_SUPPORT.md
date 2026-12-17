# AAROGEN ADMIN-001 SUPPORT

- `POST /api/v1/admin/support/tickets`: Creates `OPEN` support request (`PATIENT`, `DOCTOR`, `LABORATORY`) without exposing confidential medical reports.
- `GET /api/v1/admin/support/tickets` & `POST .../resolve` (`SUPPORT_OPERATIONS` capability): Assigns operator, updates status (`IN_PROGRESS`, `RESOLVED`, `CLOSED`), and writes `admin_audit_logs`.
