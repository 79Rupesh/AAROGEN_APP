# AAROGEN — SECURITY-004 Independent Review & Privacy Register

> [!IMPORTANT]
> Technical readiness verified in isolated synthetic environments does **not** constitute legal compliance, ABDM certification, or independent security accreditation. Qualified legal, clinical, and security professionals must sign off before production activation.

## 1. Standards Gap Summary
- **OWASP ASVS v4.0.3 / API Security Top 10 (2023):** Auth, session revocation, object-level/branch authorization, input validation, rate limiting, and `no-store` cache headers implemented and regression-tested; live WAF/distributed Redis rate-limiting requires remote staging runtime.
- **OWASP MASVS v2.0 (Android `0.10.5+17`):** `allowBackup="false"`, `networkSecurityConfig`, BiometricPrompt not treated as server MFA, zero secrets in `AndroidManifest.xml`; physical-device dynamic testing and release-keystore signing remain pending.
- **NIST SSDF (SP 800-218):** SAST (Ruff/Clippy), npm SCA, CycloneDX 1.5 SBOMs (8 components), and approval-gated CI/CD configured; hosted `bandit`/`semgrep`/`pip-audit`/`cargo-audit`/`gitleaks`/`trivy` runs pending CI execution.

## 2. Indian Healthcare Privacy & Regulatory Readiness (For Legal Review)
- **DPDP Act / IT Act & CERT-In Directions:** Explicit patient consent grant/expiry/revocation, data minimization, append-only audit trails, and 6-hour/incident escalation runbook prepared; statutory DPO designation, retention schedules, and log-retention hosting require legal counsel sign-off.
- **ABDM / Clinical Establishments:** 14-digit Health ID format and encrypted PHR/VAULT architecture implemented; **no ABDM certification or live HPR/NMC API integration is claimed** (`ENABLE_VERIFIED_NMC_BREAK_GLASS=False`).

## 3. Independent Assessor Evidence Package
- **Architecture & Threat Model:** `AAROGEN_SECURITY_004_THREAT_MODEL.md`, `AAROGEN_STAGING_001_DEPLOYMENT_RUNBOOK.md`
- **Vulnerability & Test Evidence:** `AAROGEN_SECURITY_004_VULNERABILITY_REGISTER.md`, `AAROGEN_SECURITY_004_TEST_REPORT.md`
- **SBOMs & CI:** `infrastructure/sbom/*.cdx.json`, `.github/workflows/security.yml`, `.github/workflows/staging-deploy.yml`
- **Incident Response:** `AAROGEN_SECURITY_004_INCIDENT_RESPONSE.md`
