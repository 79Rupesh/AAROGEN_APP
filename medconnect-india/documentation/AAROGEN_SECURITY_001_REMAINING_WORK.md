# AAROGEN SECURITY-001 — Remaining Work & External Blockers

1. **Privileged MFA (Phase D):** Implement TOTP / WebAuthn MFA + hashed recovery codes for System Admins, Lab Owners, Branch Admins, Doctors, and Pathologists.
2. **Distributed Redis Rate Limiting (Phase E):** Provision Redis (`REDIS_URL`) and wire atomic Redis counters across multi-worker FastAPI instances.
3. **CI/CD Security Scanners (Phase T):** Run `bandit`, `pip-audit`, `semgrep`, `gitleaks`, `trivy`, `OWASP ZAP`, and `MobSF` in CI/staging (`NOT_FOUND` in local Windows environment).
4. **Android Production Controls (Phases K/L/M/X):** Provision approved production TLS SPKI pins (`AAROGEN_SPKI_PINS`), Google Play Integrity server verification, release signing keystore outside repo, and physical-device acceptance (`NOT EXECUTED`).
5. **Production Infrastructure & Sandbox Cutover:** Align `docker-compose.yml` PostgreSQL version (`16` vs `18.4`), provision live SMS/SMTP/KMS/S3/AV providers, complete backup/restore RPO/RTO rehearsal, and obtain separate approval before mounting `branch_sandbox`, `booking_sandbox`, or `phr_sandbox` routes.
