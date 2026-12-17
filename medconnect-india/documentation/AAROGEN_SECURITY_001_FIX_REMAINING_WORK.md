# AAROGEN — SECURITY-001-FIX Remaining Work & Release Blockers

Date: 2026-12-12  
Production Release Status: **BLOCKED**

## 1. Blockers Preventing Production Release

1. **External SAST/DAST/Secret/Container/Mobile Scanners (`NOT EXECUTED` locally):**
   - Run `.github/workflows/security.yml` (`bandit`, `pip-audit`, `gitleaks`, `npm audit --omit=dev`, `export_clean_source.py`) on CI, plus `semgrep`, `trivy`, `OWASP ZAP`, and `MobSF` against the built APK and staging environment.
2. **Production TLS & Integrity Provisioning (`BLOCKED BY EXTERNAL DEPENDENCY`):**
   - Provision production primary + backup SPKI SHA-256 pins (`AAROGEN_TLS_PINS`) and release signing keystore.
   - Integrate Google Play Integrity API server-side verification for release Android builds.
3. **Device Acceptance (`NOT EXECUTED`):**
   - Execute emulator install/launch smoke test for `AAROGEN-SECURITY-001-FIX-debug.apk`.
   - Execute physical Android device acceptance testing (`NOT EXECUTED` — no physical device attached).
4. **Production Infrastructure & Sandbox Isolation Gate:**
   - Production Alembic migration lineage rehearsal, KMS custody, S3 IAM prefix isolation, live AV scanner, backup/restore RPO/RTO sign-off, and explicit release approval remain required before any production cutover.
