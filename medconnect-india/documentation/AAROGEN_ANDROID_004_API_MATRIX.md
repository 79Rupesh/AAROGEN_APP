# ANDROID-004 API and feature matrix

Paths are relative to /api/v1. All protected calls use FastAPI live session validation. Browser cookie mutations also require CSRF. The doctor UI was a role card at inspection. Vite provides profiles, consent, reports, orders and clinical forms. The native client needs its own session gate, requests, forms, bounded history and vault.

| Method and route | Body or query → result | Authorization, scope and verification |
| --- | --- | --- |
| POST /auth/login, /auth/refresh, /auth/logout | Account credentials or rotating refresh → access session or logout | Existing AuthService. Verify revocation and expiry. |
| GET /auth/me, /auth/sessions and DELETE /auth/sessions/{session_id} | Profile, owned sessions and end another session | Live account and owner match. Test switching. |
| POST /auth/mfa/enroll, /auth/mfa/activate, /auth/mfa/verify | Password → single enrollment secret and recovery codes. Code → MFA result | Password recheck, factor lockout, replay and session binding. Test another session. |
| GET /doctors/me, /doctors/laboratories | Own professional fields, active key and counts, active labs | Current doctor. No self-verification. Check unverified and inactive accounts. |
| GET and POST /doctors/consent-requests | Health ID, laboratory, purpose, duration_hours, scope and optional order_id → request or list | Matching registered lab record. SINGLE_ORDER requires the order. Test pending, expired, rejected and revoked. Audit request. |
| GET /doctors/patients and /doctors/notifications | Active grants and audit-based consent events | Only owned grants. Verify cross-account exclusion. |
| GET and POST /doctors/clinical-entries | Consent plus discriminated Consultation, Clinical note, Diagnosis or Prescription → entry ID. GET → dated entries | Verified doctor, active FULL_HISTORY and clinical_access. Test encrypted storage, attribution and patient visibility. |
| GET /doctors/consents/{consent_id}/catalog and POST /doctors/test-orders | Active test_code rows. Consent, test_codes, indication → order | Clinical grant, tenant, unique lab patient. Check duplicates. |
| GET /lab-booking/directory and /lab-booking/labs/{lab}/branches/{site}/catalog | laboratory_id filter and day → branches and offers | Isolated testing service only. |
| POST /lab-booking/labs/{lab}/branches/{site}/doctor-orders and GET …/doctor-orders/{consent_id} | Same order body → reference. Status list by consent | Clinical grant, matching lab and eligible site, audit owner. Test unrelated site and repeated submissions. |
| POST /doctors/encryption-key/challenge and /doctors/encryption-key | public_key_b64 → nonce, ephemeral key and challenge ID. Add challenge_id and pop_mac_b64 → active key | X25519 proof of possession, one use. Test binding and rotation conflicts. |
| GET /doctors/reports and /doctors/reports/{report_id}/capsule | Scoped metadata, encrypted PDF, signature and recipient capsule | Current consent, order, laboratory, verified doctor and active recipient key. Verify signature, digest, invalid recipient and revocation. |
| GET /patients/me/medical-history and POST /consent/{id}/approve, /reject, /revoke, /capsules | Patient-controlled consent, sharing and own entries | Patient session only. Never approve on behalf of a patient. |

Doctor QR resolution is unavailable through the staff-only /patients/qr/resolve contract. Doctor scheduling, signed prescription issuance, versioned drafts and amendment contracts are absent. PHR consent is distinct from doctor laboratory consent. No automatic access to PHR uploads.


## ANDROID-004 changes and responses

The original matrix above records inspection findings. The implemented doctor interface uses the following additional fields. Paths have the same /api/v1 prefix.

| Operation | Fields, checks and audit |
| --- | --- |
| GET /auth/mfa/status | Returns enabled, verified, expires_at for the authenticated session. No client-supplied session identifier. Enrollment, activation, failed attempts, recovery and disable are audited by auth.py. |
| GET /doctors/me | user_id, full_name, email, is_doctor, is_doctor_verified, nmc_number, specialization, clinic_name, encryption_key, counts. Counts deduplicate report IDs across overlapping grants. Doctor sessions require step-up. |
| GET /doctors/patients | global_patient_id, permanent_patient_id, full_name, disclosing_lab_name, laboratory_id, clinical_access, consent_id, scope, expires_at. This is the active list. |
| GET /doctors/reports?consent_id={id} | List of report_id, order_id, tenant_id, version, status, report_number, order_number, laboratory_name, signed_at, content_sha256, consent_id, consent_expires_at and permitted patient fields. Matching owned active grant required. |
| GET /doctors/reports/{report_id}/capsule?consent_id={id} | Checks the selected consent again. Returns encrypted material, recipient capsule, signer public key and status, signature, signed metadata, patient public key, digest, order, tenant and version. Protected report access is audited. |
| GET /doctors/clinical-entries?consent_id={id}&offset=0&limit=20 | Returns id, consent_id, doctor, patient, created_at and details. Audit DOCTOR_HISTORY_VIEWED. The optional limit is bounded at 100. |
| POST /doctors/clinical-entries | request_id, consent_id, details. Returns id. Audit CLINICAL_ENTRY_CREATED. |
| POST /doctors/test-orders and POST /lab-booking/labs/{lab}/branches/{site}/doctor-orders | Both accept an optional request_id in addition to consent_id, test_codes and indication. Responses include id and order_number. Branch responses include initial status. Audit DOCTOR_ORDER_CREATED. |
| GET /doctors/consents/{consent_id}/orders | Verified clinical grant, actor creation event, patient and laboratory binding. Returns id, order_number, status, created_at. Audit DOCTOR_ORDERS_VIEWED. |
| POST /doctors/encryption-key | Android supplies create_only=true. The response includes id, key_version, public_key_b64, key_fingerprint and status. Verification of one-use challenge and proof occurs before publication. |

Doctor user buckets in backend/app/api/doctor_access.py apply to these clinical handlers. They allow 120 reads, 20 mutations and 20 protected report reads per minute, each in separate buckets. Auth routes retain separate authentication and factor throttles. Public sandbox directory and catalog are subject to the testing-service middleware. Successful list reads without explicit audit events are distinct from recorded writes and protected report access. No new data paths were added to NestJS.
