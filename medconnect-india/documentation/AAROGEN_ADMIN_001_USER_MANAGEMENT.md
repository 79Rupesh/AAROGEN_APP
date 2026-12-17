# AAROGEN ADMIN-001 USER MANAGEMENT

- `GET /api/v1/admin/users`: Bounded search (`limit <= 50`) returning non-secret identity fields only (zero passwords, OTPs, tokens, or private keys).
- `POST /api/v1/admin/users/{id}/status`: Blocks self-modification (`target_user_id == actor.id`), revokes all active `user_sessions` immediately on suspension (`is_active = false`), and records `USER_SUSPENDED` / `USER_REINSTATED` in `admin_audit_logs`.
