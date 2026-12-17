# AAROGEN — SECURITY-003 WAF Readiness

**Status:** Readiness Foundation Only (Hosted WAF & DDoS protection remain **BLOCKED / NOT EXECUTED** until cloud deployment)
- **Local Nginx Rate-Limiting Verified:** `test_tls_edge` (`D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe`) verified HTTP `429` enforcement (`zone=auth rate=5r/s burst=10`, `zone=api rate=40r/s burst=40`), `client_max_body_size 15m`, and strict `Host` validation (`421`/`400`).
- **Planned Hosted WAF Rules (`PRODUCTION-001`):** OWASP Core Rule Set, stricter auth/OTP rate limits, bot/credential-stuffing mitigation, and geo/IP anomaly alerting.
