# AAROGEN ADMIN-001 PRIVACY GOVERNANCE

- `POST /api/v1/admin/privacy/requests`: Creates `PENDING` governance request (`ACCESS`, `CORRECTION`, `EXPORT`, `RESTRICTION`, `RETENTION_REVIEW`).
- `POST /api/v1/admin/privacy/requests/{id}/decide` (`PRIVACY_GOVERNANCE` capability): Enforces `reviewed_by <> subject_user_id` (`403` on self-review), records mandatory `decision_note`, and never deletes signed clinical/financial/audit records.
