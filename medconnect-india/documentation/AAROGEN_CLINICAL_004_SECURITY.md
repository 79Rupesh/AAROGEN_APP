# AAROGEN CLINICAL-004 — Security & Authorization Summary

- **Doctor Session Assurance:** All doctor clinical/appointment endpoints enforce `require_doctor_session` (active session, role `is_doctor`, rate-limiting, 15-minute MFA step-up assurance).
- **Professional & Consent Gates:** Clinical writes/reads enforce `user.is_doctor_verified`, active `ConsentGrant` (`FULL_HISTORY`, `clinical_access=True`, unexpired) with `FOR UPDATE` locking.
- **PostgreSQL RLS:** `ENABLE` and `FORCE ROW LEVEL SECURITY` on all 5 new tables (`clinical_consultations`, `doctor_signing_keys`, `clinical_prescriptions`, `doctor_availability_slots`, `doctor_appointments`) verified under non-superuser `medconnect_app_user`.
- **Audit Trail:** All draft, update, finalize, amend, discard, key enroll/revoke, Rx issue/signature-fail, PDF view, and appointment events persist to `audit_events`.
