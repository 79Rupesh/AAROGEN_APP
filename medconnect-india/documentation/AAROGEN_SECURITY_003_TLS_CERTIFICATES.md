# AAROGEN — SECURITY-003 TLS & Certificate Management

- **Local HTTPS Acceptance (Verified):** `run_parity.py --backend-integration` with `BIFIX_NGINX=D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe` passed `test_tls_edge` (`TEST ONLY TLS verified, Nest reader, routes, host, cache and CSP passed`).
- **Nginx TLS Settings (`nginx.staging.conf`):** `ssl_protocols TLSv1.2 TLSv1.3`, `ssl_session_tickets off`, HSTS on production/staging, `X-Frame-Options DENY`, `X-Content-Type-Options nosniff`.
- **Android Pinning Readiness:** `PinnedHttpClient` enforces SPKI SHA-256 pins (`security_001_fix_pinning_test.dart`); active + backup pins required prior to `PRODUCTION-001`.
- **Production Domain & ACME Certificates:** **BLOCKED** pending domain ownership & `PRODUCTION-001` approval.
