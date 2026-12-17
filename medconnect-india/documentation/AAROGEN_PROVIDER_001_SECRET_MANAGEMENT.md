# AAROGEN PROVIDER-001 SECRET MANAGEMENT

- **No Hardcoded Secrets:** Zero API keys, service-account JSONs, SMTP passwords, or private signing keys exist in source, APKs, Windows EXEs, or clean source ZIPs.
- **Redacted Logging & Monitoring:** `GET /api/v1/providers/status` (`backend/app/api/v1/providers.py`) requires active `LAB_ADMIN` membership and returns only `{category, mode, configured, live_enabled}`.
- **Secret Rotation:** Rotate `PROVIDER_CALLBACK_SIGNING_SECRET`, `OTP_PEPPER`, `SECRET_KEY`, and vendor credentials via external secret manager (AWS Secrets Manager / Vault) during future live onboarding.
