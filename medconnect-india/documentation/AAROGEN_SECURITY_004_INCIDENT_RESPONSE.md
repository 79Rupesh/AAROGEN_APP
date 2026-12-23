# AAROGEN — SECURITY-004 Incident Response Runbook

**Rule:** Never automatically delete clinical/audit records or rotate production keys without authorized sign-off. Preserve all forensic evidence.

1. **Suspected Account Compromise / Unauthorized Record Access:**
   - Revoke active sessions via server-side session revocation (`POST /api/v1/admin/users/{id}/revoke-sessions` or `is_active=false` by authorized admin with MFA).
   - Preserve `audit_logs`, `medical_record_access_logs`, and Nginx/FastAPI `X-Request-ID` logs.
2. **Credential or Secret Exposure:**
   - Identify exposure scope (`git`, CI logs, env files). Do not rewrite git history automatically.
   - Obtain authorized approval to rotate affected `SECRET_KEY`, `OTP_PEPPER`, provider API tokens, or KMS/signing keys; verify in-flight OTP/session invalidation.
3. **Provider Outage / Callback Anomaly:**
   - Switch affected provider mode to `DISABLED` or `SANDBOX` if authorized; inspect `finance_payment_events` and outbox dead-letter counts via `/api/v1/providers/status` and `/api/v1/metrics`.
4. **Financial Inconsistency / Report Integrity Failure:**
   - Halt affected branch settlement/release; verify ledger balance (`unbalanced=0`) and Ed25519/SHA-256 report digests; issue formal correction/withdrawal rather than mutating released V1/V2 records.
5. **Database or Backup Failure:**
   - Fail closed (health/readiness return `503`); verify latest encrypted `pg_dump` checksum and execute `pg_restore` to an isolated instance before cutover.
