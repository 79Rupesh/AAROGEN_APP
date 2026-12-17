# AAROGEN PROVIDER-001 FAILURE & RECOVERY

Verified controlled failure behavior in `backend/tests/test_provider_001.py`, `test_provider_readiness.py`, `integration_redis.py`, and `test_gateway002.py`:
- **SMTP Outage:** Returns `EmailDispatchResult(accepted=False, error_code="SMTP_DELIVERY_FAILED")` with zero code leakage.
- **Scanner Unavailable / Timeout:** Returns `Verdict.UNAVAILABLE`, keeping documents quarantined.
- **KMS Key Mismatch:** `ManagedKMS.unwrap` raises `ValueError("Invalid data key")`.
- **Callback Replay / Expiry / Tampering:** Rejected with `REPLAY_DETECTED`, `CALLBACK_EXPIRED`, or `SIGNATURE_MISMATCH`.
- **Redis Outage:** `/api/v1/ready` returns `503 degraded`; sensitive rate limits fail closed or fall back to PostgreSQL per policy.
