# AAROGEN SECURITY-001 — Infrastructure, Scan, Incident Response & Disaster Recovery

## Infrastructure & Security Scans
- `npm audit --omit=dev` (`frontend-vite/` & `frontend/`): Exit `0`, `0` production vulnerabilities.
- `flutter analyze --no-pub` (`apps/android/`): Exit `0`, `No issues found!`.
- `scripts/export_clean_source.py` + `test_clean_source_export_excludes_secrets_pgdata_keys_and_apks`: Exit `0`, `testzip()` PASS.
- **Scanners Not Installed Locally (Required in CI/CD):** `bandit`, `pip-audit`, `semgrep`, `gitleaks`, `trivy`, `OWASP ZAP`, `MobSF`.

## Incident Response & Disaster Recovery Summary
- **Incident Response:** Revoke compromised `user_sessions` (`is_revoked=true`), rotate `SECRET_KEY`/`OTP_PEPPER` (invalidating sessions), revoke compromised `pathologist_signing_keys` / `doctor_encryption_keys`, preserve immutable `audit_events` and `branch_denial_logs`, and quarantine affected `phr_sandbox` objects.
- **Disaster Recovery:** Encrypted `pg_dump` backup/restore verified on disposable PostgreSQL 18.4 (`BACKEND-001` & `VAULT-002`); production RPO/RTO acceptance and off-site encrypted object-storage replication rehearsal remain required before go-live.
