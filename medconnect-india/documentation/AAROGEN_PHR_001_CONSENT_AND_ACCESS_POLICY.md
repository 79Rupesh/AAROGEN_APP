# AAROGEN PHR-001 — Consent & Access Policy

- **Default Deny:** A valid 14-digit Health ID alone grants zero access to another patient's PHR.
- **Server-Side Enforcement:** `_require_patient_or_consent()` validates `actor.global_patient_id == patient_id` or an active, non-revoked, non-expired `PHRConsentGrant` matching `scope` (`FULL_TIMELINE`, `SINGLE_RECORD` + `allowed_record_id`, `EMERGENCY_SUMMARY`).
- **Immediate Revocation:** `POST .../consents/{consent_id}/revoke` sets `status='REVOKED'` and `revoked_at`, immediately blocking subsequent timeline, record, and download calls (`403`).
- **Durable Audit:** Every allowed view/upload/download/grant/revoke and every denied access attempt records a `PHRAccessLog` row with `actor_user_id`, `actor_role`, `consent_id`, `consent_version`, `purpose`, `action`, and `outcome`.
