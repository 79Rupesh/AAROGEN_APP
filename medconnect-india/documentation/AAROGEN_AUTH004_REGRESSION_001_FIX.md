# AAROGEN AUTH004-REGRESSION-001 — Repair Summary

## Changes Applied (No Schema / Migration Changes)

1. **`backend/app/core/logging.py` (line 20):**
   Added a negative lookbehind `(?<![A-Za-z0-9])` to the Indian phone regex:
   ```python
   (re.compile(r'(?<![A-Za-z0-9])(?:\+91[-\s]?)?[6-9]\d{9}\b'), r'[REDACTED_PHONE]')
   ```
   - Standalone Indian mobile numbers (`9876543210`, `+91 9876543210`, `+91-9876543210`) continue to be redacted.
   - Alphanumeric substrings inside UUIDs (e.g., `ab6789123456`) are no longer misclassified as phone numbers.
2. **`backend/app/services/audit.py` (lines 23-32):**
   Preserved `uuid.UUID` objects and canonical UUID strings (`str(uuid.UUID(v)) == v.lower()`) intact in `AuditEvent.details`, while continuing to redact sensitive keys (`password`, `token`, `secret`, `private_key`, `access_token`, `refresh_token`) and run `redact_sensitive_text(v)` on all non-UUID string values.

## Preserved Invariants

- Existing Alembic head `0020_branch_sandbox_schema` unchanged (no new migration required).
- `AuditEvent` immutability, `CRITICAL_ALERT_ACK` structured `details["alert"]` UUID reference, and `PATTERNS_TO_REDACT` PII protection preserved.
