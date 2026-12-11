# AAROGEN AUTH004-REGRESSION-001 — Root Cause

## Failing Test

`tests/auth004_clinical_diagnostic.py::test_critical_alert_acknowledgement_preserves_structured_reference`

## Observed Diagnostic Output (Before Fix)

```text
Clinical control acknowledged=True, candidate acknowledged=False, candidate audit reference matches UUID=False, matches redactor=True
AssertionError: The accepted acknowledgement must remain visible on its source alert
```

## Exact Root Cause

1. In `backend/app/core/logging.py` (line 20), the Indian phone number regex:
   ```python
   (re.compile(r'(?:\+91[-\s]?)?[6-9]\d{9}\b'), r'[REDACTED_PHONE]')
   ```
   had a trailing word boundary `\b` **but no leading boundary**.
2. In `candidate = UUID("aaaaaaaa-bbbb-4ccc-8ddd-ab6789123456")`, the final 12-character hex node `ab6789123456` contains `6789123456` immediately after `ab`.
3. `record_audit_event()` (`backend/app/services/audit.py:26`) called `redact_sensitive_text(v)` on `details={"alert": str(alert_id)}`, turning `"aaaaaaaa-bbbb-4ccc-8ddd-ab6789123456"` into `"aaaaaaaa-bbbb-4ccc-8ddd-ab[REDACTED_PHONE]"`.
4. Consequently, `GET /laboratories/{lab_id}/critical-alerts` failed to match `ack.details->>'alert' = a.id::text`, returning `acknowledged=False` for `candidate`.
