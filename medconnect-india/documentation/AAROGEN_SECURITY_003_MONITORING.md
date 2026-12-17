# AAROGEN — SECURITY-003 Monitoring & Observability

- **Implemented Telemetry:**
  - `SafeLoggingMiddleware` (`backend/app/main.py`): assigns `X-Request-ID`, logs `method`, matched `route`, `status_code`, and latency without patient, document, or credential values.
  - FastAPI `/api/v1/health` & `/api/v1/admin/health`, NestJS `/api/v1/health`, and Nginx `/nginx-health` (`127.0.0.1:18080`) + `/nest-health` (verified in `test_tls_edge` and `run_admin001_chromium.py`).
- **Proposed Staging/Production Infrastructure (`PRODUCTION-001`):** Prometheus + Grafana + OpenTelemetry collector restricted to private ops network, alerting on 5xx spikes, DB/Redis unavailability, certificate expiry, failed MFA/admin access, and financial reconciliation discrepancies.
