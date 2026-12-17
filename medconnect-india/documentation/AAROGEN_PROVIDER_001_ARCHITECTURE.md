# AAROGEN PROVIDER-001 ARCHITECTURE

- **Sole Clinical Writer:** FastAPI (`backend/app/main.py`) remains authoritative.
- **Explicit Adapter Boundary:** Every external category (`fcm`, `sms_otp`, `smtp`, `object_storage`, `kms`, `malware_scanning`) uses explicit mode flags in `Settings` (`backend/app/core/config.py`) and refuses mock/insecure configurations in `production`/`staging`.
- **Zero-PII External Messages:** External push fragments (`provider_readiness.py`) carry only an opaque `ref` UUID; SMS OTPs and reset emails omit clinical results, diagnoses, and Health IDs.
- **Fail-Closed Defaults:** Missing/unresponsive scanners return `Verdict.UNAVAILABLE`; invalid KMS key contexts raise `ValueError`; `MockSMSProvider` and `MockEmailProvider` raise `RuntimeError` in `production`.
