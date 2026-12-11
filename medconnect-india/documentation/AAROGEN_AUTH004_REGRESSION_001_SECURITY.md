# AAROGEN AUTH004-REGRESSION-001 — Security Verification

Added `backend/tests/test_critical_alert_security.py` covering:

1. **UUID Preservation vs Phone Redaction (`test_redactor_preserves_uuids_and_redacts_phones`):**
   - `aaaaaaaa-bbbb-4ccc-8ddd-ab6789123456` and all-numeric-node `aaaaaaaa-bbbb-4ccc-8ddd-234567890123` are preserved intact in both `redact_sensitive_text` and `record_audit_event`.
   - Real phone numbers (`+91 9876543210`, `9876543210`) are redacted to `[REDACTED_PHONE]`.
2. **Negative Authorization & Isolation (`test_critical_alert_negative_security_and_isolation`):**
   - Receptionist without `REVIEW_RESULT`: `403`.
   - Cross-laboratory Technician (Lab B -> Lab A): `403`.
   - Cross-tenant alert ID (Lab A tech -> Lab B alert under Lab A path): `404`.
   - Missing alert UUID: `404`; malformed alert ID (`not-a-uuid`): `422`.
   - Inactive user, expired `UserSession`, and revoked `UserSession`: `401`/`403`.
   - Duplicate acknowledgement idempotency: second `POST` returns `200 {"acknowledged": True}` with exactly `1` `CRITICAL_ALERT_ACK` row in `audit_events` for Lab A and `0` for Lab B.
