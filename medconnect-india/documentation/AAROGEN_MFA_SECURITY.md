# AAROGEN SECURITY-001-FIX — Privileged MFA Security

- **Target Roles:** System administrators, Laboratory owners, Branch administrators, Doctors, Pathologists.
- **Cryptography:** RFC 6238 HMAC-SHA1 6-digit TOTP (`30s` period, `±1` step window) with secrets encrypted at rest via AES-256-GCM (`aarogen-mfa-secret-v1`); 8 single-use recovery codes stored as `HMAC-SHA256(OTP_PEPPER, code)`.
- **Protections:** Password re-verification required for `/mfa/enroll` and `/mfa/disable`; `last_used_step` prevents TOTP code replay; `5` consecutive failures trigger `15`-minute `429` lockout; disabling MFA revokes all active `UserSession` rows; all lifecycle events audited in `audit_events`.
- **Safe Rollout:** Opt-in enrollment (`0025_security_001_mfa`) avoids locking out existing users before operational enrollment & recovery procedures are approved.
