# AAROGEN SECURITY-001-FIX — Independent Audit

## Audit of Reported SECURITY-001 Baseline

| Reported Control | Baseline Status | Gap Found | Closure Action |
| --- | --- | --- | --- |
| Argon2id `password_needs_rehash()` | **IMPLEMENTED BUT NOT VERIFIED** | Helper existed in `security.py` but was not called during login (`auth_service.py`). | Wired into `authenticate_user()` + tested with weak-param hash (`m=16384`→`m=65536`). |
| Privileged MFA | **MISSING** | No TOTP/WebAuthn enrollment, replay protection, or hashed recovery codes existed. | Implemented RFC 6238 TOTP + AES-GCM secret encryption + recovery codes + `0025_security_001_mfa` + `/mfa/*` endpoints. |
| Redis Distributed Rate Limiting | **CONFIGURATION ONLY** | `REDIS_URL` was added to `config.py` with no Redis client implementation. | Implemented atomic RESP2 `MULTI/INCR/EXPIRE/TTL/EXEC` `check_rate_limit()` (`app/core/rate_limit.py`) + outage policy tests. |
| Android TLS Pinning | **CONFIGURATION ONLY** | `SecurityIntegrityPolicy` validated pin string format, not actual TLS handshakes. | Implemented `PinnedHttpClient` (`pinned_http_client.dart`) with ASN.1 DER SPKI SHA-256 verification on live TLS connections. |
| Android Device Integrity | **MISSING** | No native `FLAG_DEBUGGABLE` / signing-cert / root-indicator channel existed. | Added `aarogen/integrity` MethodChannel in `MainActivity.kt`. |
| Security-Hardened APK | **MISSING** | Latest APK (`0.3.1+4`) predated `SECURITY-001` changes. | Built & verified `AAROGEN-SECURITY-001-FIX-debug.apk`. |
| CI Security Gates | **MISSING** | No `.github/workflows/security.yml` existed. | Added `.github/workflows/security.yml` (`bandit`, `pip-audit`, `npm audit`, `gitleaks`, `export_clean_source.py`). |
