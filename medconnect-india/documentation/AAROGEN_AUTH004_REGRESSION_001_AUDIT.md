# AAROGEN AUTH004-REGRESSION-001 — Audit

## Scope Inspected

- `backend/tests/auth004_clinical_diagnostic.py`
- `backend/app/api/v1/billing.py` (`critical_alerts`, `acknowledge_alert`)
- `backend/app/services/audit.py` (`record_audit_event`)
- `backend/app/core/logging.py` (`PATTERNS_TO_REDACT`, `redact_sensitive_text`)
- `backend/app/models/audit.py` (`AuditEvent`)
- `backend-nest/test/run_parity.py`
- `backend/tests/test_multitenant_rls.py`, `backend/tests/vault_fixtures.py`, `backend/tests/branch_test_support.py`

## Request Lifecycle Traced

1. `POST /api/v1/laboratories/{laboratory_id}/critical-alerts/{alert_id}/acknowledge` (`billing.py:507`) authorizes `Permission.REVIEW_RESULT` via `TenantSecurityDependency` and `get_current_user`.
2. Acquires `pg_advisory_xact_lock(hashtextextended(:key, 0))` and verifies `audit_events` row exists for `(id=alert_id, laboratory_id=laboratory_id, event_type='CRITICAL_VALUE_ALERT')`.
3. Calls `record_audit_event(db, "CRITICAL_ALERT_ACK", user_id=user.id, laboratory_id=laboratory_id, details={"alert": str(alert_id)})`.
4. `record_audit_event` (`audit.py:26`) passed every string value in `details` through `redact_sensitive_text(v)`.
5. `GET /api/v1/laboratories/{laboratory_id}/critical-alerts` (`billing.py:485`) checks `EXISTS(SELECT 1 FROM audit_events ack WHERE ... AND ack.details->>'alert' = a.id::text)`.
