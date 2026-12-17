# AAROGEN ADMIN-001 DOCTOR VERIFICATION

- `POST /api/v1/admin/doctors/applications`: Records `PENDING` verification with `nmc_registration_ref`.
- `POST /api/v1/admin/doctors/applications/{id}/decide`: Enforces `reviewed_by <> submitted_by`; sets `users.is_doctor_verified` only on explicit `VERIFIED` / `SUSPENDED` / `REJECTED` decision with audit record.
