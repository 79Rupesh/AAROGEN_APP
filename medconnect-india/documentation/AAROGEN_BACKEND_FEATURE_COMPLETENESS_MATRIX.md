# AAROGEN BACKEND FEATURE COMPLETENESS MATRIX

| Domain / Capability | Backend Contract | Status | Notes / Boundaries |
| --- | --- | --- | --- |
| Core Auth, Sessions, Refresh Rotation & MFA | `/api/v1/auth/*` (`auth.py`) | **VERIFIED** | Argon2id + rehash, HttpOnly cookies, CSRF, session revocation, TOTP MFA |
| Health & Readiness Probes | `/api/v1/health`, `/api/v1/ready` (`health.py`) | **VERIFIED** | Liveness DB probe + readiness DB & optional Redis `PING` probe |
| Permanent 14-digit Health ID & Patient Identity | `/api/v1/patients/*` (`patients.py`, `patient_id_service.py`) | **VERIFIED** | Non-secret 14-digit Health ID, blind-index lookup, legacy compatibility |
| Multi-Tenant RLS & Pool Isolation | PostgreSQL `FORCE ROW LEVEL SECURITY` + `set_config(..., true)` | **VERIFIED** | Verified under `medconnect_app_user` (`NOBYPASSRLS`) across pooled tx |
| Doctor Portal, Consent & Clinical 004 | `/api/v1/doctors/*`, `/api/v1/consent/*`, `/api/v1/clinical_004/*` | **VERIFIED WITH LIMITATIONS** | 15-min MFA required; live NMC/HPR break-glass disabled by default |
| Laboratory Diagnostics, QC & Pathologist Signing | `/api/v1/diagnostics/*`, `/api/v1/qc/*` | **VERIFIED WITH LIMITATIONS** | Synthetic QC policies only; workstation-only signing (`BROWSER_WORKSTATION_REQUIRED`) |
| Billing, Catalog, Inventory & Resources | `/api/v1/billing/*`, `/api/v1/inventory/*`, `/api/v1/resources/*` | **VERIFIED WITH LIMITATIONS** | Unpaid invoice voiding with mandatory reason & audit; live payment gateway **BLOCKED** |
| Distributed Rate Limiting | `backend/app/core/rate_limit.py` | **VERIFIED WITH LIMITATIONS** | Redis RESP2 atomic counter + PostgreSQL/fail-closed fallback tested; live Redis daemon not run on Windows |
| Booking, Branch Sandbox, PHR/Vault, Gateway-002 | `booking/`, `branch_sandbox/`, `phr/`, `lab-gateway/` | **VERIFIED (SANDBOX ONLY)** | Isolated schemas (`booking_sandbox`, `branch_sandbox`, `phr_sandbox`, `gateway_test`); excluded from production `main.py` |
| External Providers (SMS/Email/KMS/S3/Antivirus/Analyzers) | `notifications.py`, `kms.py`, `object_store.py`, `connectors/` | **BLOCKED** | Deferred to `PROVIDER-001` / hardware acceptance |
