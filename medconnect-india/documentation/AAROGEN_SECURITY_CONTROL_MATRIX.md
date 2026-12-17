# AAROGEN SECURITY-001 — Security Control Matrix

Reference Standards (used as engineering baselines; **not** a claim of formal certification):
- **OWASP ASVS v4.0.3**
- **OWASP MASVS v2.1.0 / MASTG**
- **OWASP API Security Top 10 (2023)**
- **OWASP Web Application Top 10 (2021)**
- **NIST SSDF (SP 800-218)**

| Control Area | Standard Mapping | Implementation Status | Evidence |
| --- | --- | --- | --- |
| Password Hashing & Rehash | ASVS V2.4 | **IMPLEMENTED AND VERIFIED** — Argon2id (`time=2, mem=64MB, p=4`) + transparent login rehash (`password_needs_rehash()`) | `backend/app/core/security.py`, `backend/app/services/auth_service.py` |
| Privileged MFA (TOTP) | ASVS V2.8 | **IMPLEMENTED AND VERIFIED** — RFC 6238 TOTP, AES-256-GCM secret encryption, HMAC-SHA256 single-use recovery codes, replay prevention, 5-attempt lockout (`429`), session revocation on disable | `backend/app/core/mfa.py`, `0025_security_001_mfa.py`, `backend/app/api/v1/auth.py` |
| Session, Cookie & CSRF | ASVS V3 / V4 | **IMPLEMENTED AND VERIFIED** — HttpOnly + SameSite=Lax + `X-CSRF-Token` + atomic refresh rotation | `backend/app/api/v1/auth.py` |
| Distributed Rate Limiting | ASVS V11 / API4:2023 | **IMPLEMENTED AND VERIFIED** — Atomic asyncio RESP2 Redis (`MULTI/INCR/EXPIRE NX/TTL/EXEC`) with fail-closed & PostgreSQL `ip_rate_limits` fallback | `backend/app/core/rate_limit.py`, `test_security_001_fix.py` |
| Object & Tenant Authorization | API1:2023 / API3:2023 | **IMPLEMENTED AND VERIFIED** — Server-derived `TenantContext` + PostgreSQL `FORCE ROW LEVEL SECURITY` (verified post-restore on PG 18.4) | `backend/app/api/deps.py`, `alembic/`, `verify_mfa_0025.py` |
| Security Headers & Docs Gate | ASVS V14.4 | **IMPLEMENTED AND VERIFIED** — `nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`, prod `/docs` disabled | `backend/app/main.py` |
| Native Android Storage & Screen | MASVS-STORAGE / PLATFORM | **IMPLEMENTED AND VERIFIED** — `FLAG_SECURE`, `IS_SENSITIVE` clipboard, `flutter_secure_storage`, R8 release rules | `MainActivity.kt`, `build.gradle.kts` |
| Network & TLS Pinning | MASVS-NETWORK | **IMPLEMENTED AND VERIFIED** — Real ASN.1 DER X.509 SPKI SHA-256 pinning + fail-closed `badCertificateCallback` | `lib/app/pinned_http_client.dart`, `security_001_fix_pinning_test.dart` |
| Native Integrity Signals | MASVS-RESILIENCE | **PARTIAL** — `aarogen/integrity` MethodChannel (`isDebuggable`, `hasTestKeys`, `suBinaryPresent`, `signingCertSha256`); Play Integrity API token verification **BLOCKED BY EXTERNAL DEPENDENCY** | `MainActivity.kt`, `integrity_policy.dart` |
| Supply Chain, CI & Export Hygiene | NIST SSDF | **PARTIAL** — `.github/workflows/security.yml` (`bandit`, `pip-audit`, `npm audit --omit=dev`, `gitleaks`), `export_clean_source.py` + `testzip()`; local SAST/DAST binaries **NOT EXECUTED** on host | `.github/workflows/security.yml`, `scripts/export_clean_source.py` |
