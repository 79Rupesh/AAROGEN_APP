# AAROGEN ADMIN-001 LAB VERIFICATION

- `POST /api/v1/admin/laboratories/applications`: Submits `PENDING` application with `evidence_ref`.
- `POST /api/v1/admin/laboratories/applications/{id}/decide`: Supports `INFO_REQUESTED`, `APPROVED`, `REJECTED`, `SUSPENDED` with mandatory `decision_note`.
- Enforces `reviewed_by <> submitted_by` in both API and PostgreSQL `CHECK` constraint; updates `laboratories.is_active` only on `APPROVED`/`SUSPENDED`.
