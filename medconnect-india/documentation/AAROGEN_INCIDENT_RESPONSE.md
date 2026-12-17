# AAROGEN SECURITY-001 — Incident Response Runbook

1. **Containment:** Revoke affected `user_sessions` (`is_revoked = true`), disable compromised accounts (`users.is_active = false`), and revoke compromised `pathologist_signing_keys` / `doctor_encryption_keys`.
2. **Credential Rotation:** Rotate `SECRET_KEY`, `OTP_PEPPER`, database role passwords (`medconnect_app_user`, `medconnect_migrator`), and external SMS/SMTP/KMS credentials.
3. **Preservation:** Preserve append-only `audit_events`, `branch_audit_events`, `branch_denial_logs`, and `booking_sandbox.quality_decision` without truncating history.
4. **Recovery & Review:** Restore from verified encrypted backups on isolated infrastructure, validate `alembic current` and RLS policies, and complete independent security sign-off before resuming traffic.
