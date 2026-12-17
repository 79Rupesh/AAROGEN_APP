# AAROGEN PROVIDER-001 END-TO-END SYNTHETIC ACCEPTANCE REPORT

Date: 2026-12-15 · Mode: Isolated Synthetic / Disposable PostgreSQL 18.4 · Live External Providers: **BLOCKED**

| Scenario | Scope Verified | Evidence |
| --- | --- | --- |
| **A — Notification Delivery** | Booking notification outbox, leased worker, duplicate suppression, expired-lease reclaim, authorized inbox access | `ANDROID006` (`10 passed`), `test_provider_readiness.py` (`15 passed`), `--backend-integration` |
| **B — Account Verification** | OTP generation/expiry/attempts/replay, SMTP header-injection rejection, production mock rejection, redacted logs | `AUTH-004` (`202 passed, 32 skipped`), `test_provider_001.py` |
| **C — Document Protection** | Private S3 tenant prefix & HTTPS checks, fail-closed quarantine, wrong-patient denial, Doctor consent revocation | `VAULT-002` (`98 passed`), `test_provider_001.py` |
| **D — Encryption & KMS** | Tenant-scoped DEK wrap/unwrap, wrong-context failure, KMS key mismatch denial, Ed25519 signature preservation | `VAULT-002` (`98 passed`), `test_provider_001.py` |
| **E — Clinical Report Updates** | Workstation release, V1/V2 preservation, obsolete print denial, withdrawn report restriction | `CLINICAL004` (`1 passed`), `CLINICAL005` (`3 passed`), `GATEWAY002` (`3 passed`) |
