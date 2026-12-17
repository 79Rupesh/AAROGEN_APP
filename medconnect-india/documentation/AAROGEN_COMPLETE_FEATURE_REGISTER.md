# AAROGEN COMPLETE FEATURE REGISTER

15 December 2026 · TEST ONLY · Production BLOCKED

## Reading the evidence

The table separates code availability, an exercised surface and untested parity. Each path is relative to medconnect-india. In contracts, **A** expands to `/api/v1`, **B** to `/api/v1/lab-booking`, **S** to `/api/v1/lab-booking/labs/{lab}/branches/{site}`, **Q** to `/api/v1/lab-booking/labs/{lab}/quality` and **R** to `/sandbox/laboratories/{lab_id}`. A path labelled main belongs to the general application. It is not an assertion that it is exposed by the integration dispatcher. The Python module column expands under `backend/app/` with suffix `.py`. No route is inferred from a UI label.

Client sources used in the rows

- Android patient, doctor, staff and access map respectively to `apps/android/lib/features/patient/booking_screen.dart` and `patient_dashboard.dart`, `apps/android/lib/features/doctor/doctor_workspace.dart`, `apps/android/lib/features/lab/lab_workspace.dart` and `apps/android/lib/features/auth/auth_screen.dart`.
- Windows lab roles use `apps/desktop/src/main.tsx`, `apps/desktop/src-tauri/src/commands.rs` and `apps/desktop/src-tauri/src/api.rs`. No patient or doctor desktop portal is assumed.
- Web patient, doctor and lab map to `frontend-vite/src/pages/patient/PatientPortal.tsx`, `frontend-vite/src/pages/doctor/DoctorPortal.tsx` and `frontend-vite/src/pages/lab/LabPortal.tsx`. Next has separate build and listener evidence in [web acceptance](AAROGEN_WEB_STAGING_ACCEPTANCE.md).
- L = `backend/tests/lab002_acceptance.py`, W = `frontend/e2e/lab002-browser.mjs`, D = `frontend/e2e/desktop002.mjs`, M = `apps/android/integration_test/doctor004_test.dart` and `lab005_live.dart`, P = `apps/android/integration_test/integration_booking_test.dart`.
- B3 = `backend/tests/test_branch_policy_review.py`, C4 = `backend/tests/test_clinical_004.py`, C5 = `backend/tests/clinical005_acceptance.py`, G = `backend/tests/gateway002_acceptance.py`, N = `backend/tests/android006_acceptance.py`, I = `backend/tests/integration_fix.py`, V = `backend/tests/test_vault_002_api.py`. Other test filenames refer to backend/tests unless qualified. A reference locates evidence or a test target. Actual execution status is in the [test report](AAROGEN_BACKEND_INTEGRATION_001_FIX_TEST_REPORT.md) and [device ledger](AAROGEN_BACKEND_INTEGRATION_001_FIX_E2E_REPORT.md). “Source” records an implementation inspected without full acceptance.

## Workspaces and domains

| Domain | Contract | Python module | Client UI and observed scope | Backend and security | Evidence | Dependency or next action |
| --- | --- | --- | --- | --- | --- | --- |
| Android patient | GET B/directory, POST S/bookings | booking/app | Booking screen, search, slot and confirmation | Tested capacity, server price, own history | L, P | Repeat on physical hardware |
| Android doctor | GET A/doctors/patients, POST S/doctor-orders | booking/app | Authorized patient and order workspace, some actions through repository | Current grant and MFA tested | L, M | Complete physical device review |
| Android lab owner | GET B/labs/{lab}/workspaces | booking/staff | Staff workspace source | Tenant and branch assignments tested | L, M | Device role matrix |
| Android branch admin | GET S/operations | booking/staff | Branch context and operational summary source | Mandate and staff scope tested | L, M | Repeat revocation in UI |
| Android receptionist | GET S/queue, POST S/bookings/{booking}/check-in | booking/app | Booking desk source | Check-in tied to patient and branch | L, M | Verify physical scan path |
| Android technician | GET S/bench, POST S/corrections/{order} | booking/bench, booking/corrections | Assigned work and correction flow | Assignment, QC and immutable V1 | L, C5, M | Recheck scope on resume |
| Android phlebotomist | GET S/visits, POST S/visits/{booking}/handoff | booking/home | Visit workflow source | Assigned field custody tested | L, M | Field device acceptance |
| Android pathologist | GET S/review-tasks | booking/staff | Work scheduling, no native signing | Browser workstation enforced | L, M | Keep signing restricted |
| Windows lab owner | GET S/operations | booking/staff | Operations source | Bound workspace and lab | L, D | Repeat owner UI on TLS |
| Windows branch admin | GET S/review-tasks | booking/staff | Review metadata source | No unauthorized clinical detail | L, D | Repeat mandate and review UI |
| Windows receptionist | POST S/resolve-card, POST S/bookings/{booking}/payment | booking/staff, booking/app | Actual installed QR and document preview | Invalid card rejection observed | D, L | Test devices separately |
| Windows technician | POST S/bench/{barcode}/receive, POST S/bench/{barcode}/review | booking/bench | Receipt, scan and review controls | Assignment and duplicate controls | D, L | Rehearse outage |
| Windows phlebotomist | POST S/visits/{booking}/collect | booking/home | Visit and handoff source | Custody and visit authorization | D, L | Repeat fixed-origin UI |
| Windows pathologist | GET S/review-tasks, GET S/assigned-cases | booking/staff, booking/release | Metadata and workstation status source | No native sign IPC. Attestation required | D, L | Keep restriction and repeat denial |
| Patient web | GET A/patients/me/reports, GET A/patients/reports/{report_id}/encrypted | booking/app | Actual booking and report viewer | Browser key, hash and negative access | W, L | Built-origin browser sweep |
| Doctor web | POST S/doctor-orders, GET A/doctors/reports/{report_id}/capsule | booking/app | Order UI, capsule checked by browser API | Consent and key proof | W, L | Complete consent UI replay |
| Laboratory web | POST S/cases/{order}/verify, POST S/cases/{order}/release | booking/release | AssignedClinicalWork.tsx and signing controls | Independent enrollment, session and QC | W, L | Approved SOP and workstation governance |
| Platform admin | GET A/doctors/verification-queue, POST A/doctors/{doctor_id}/verification | api/v1/doctors | Main admin contract only, no integrated console proven | Source only, privileged review | Source, test_critical_security_verification.py | Role-specific console acceptance |
| Laboratory registration | POST A/laboratories | api/v1/laboratories | Main only, no integrated registration demonstrated | Source, authenticated creation | Source | Verify owner onboarding |
| Ownership verification | POST R/owner-claims, POST R/ownership-reviews/{review_id}/decisions | branch_sandbox/app | LabGovernancePage.tsx, partial | Branch review tested, independent decision | B3 | External verification authority |
| Branch lifecycle | POST R/branches, POST R/branches/{branch_id}/verify-site | branch_sandbox/app | BranchDirectoryCard.tsx | Synthetic site evidence required | B3, L | Validate real evidence separately |
| Staff permissions | POST R/branches/{branch_id}/staff-assignments/{membership_id}/revoke | branch_sandbox/app | Lab management partial | Revocation rechecked on use | B3, L, N | Repeat every client after revoke |
| Enrollment | POST A/patients/otp/verify, POST A/patients/register | api/v1/patients | Main and Android account flow | Synthetic OTP and identity checks | test_android002.py | Approved identity provider |
| ID and card | GET A/patients/card, POST S/resolve-card | booking/app, booking/staff | Patient web, Android, receptionist | Patient lookup is scoped, no general access from QR | W, D, L | Physical camera and recovery |
| Reconciliation | POST R/legacy-attributions/{record_origin_id}/resolve | branch_sandbox/app | No complete reconciliation UI verified | Attribution source. No general patient merge demonstrated | Source | Independent identity reconciliation review |
| Patient history | GET A/patients/me/medical-history | api/v1/clinical_entries | Android patient and doctor repository | Current sharing grant and own history | M, L | History UX and deletion review |
| Consultations | POST A/doctors/consultations, POST A/doctors/consultations/{consultation_id}/finalize | api/v1/clinical_004 | Doctor drafts and patient history | Tested in clinical suite | C4, M | Production authorization review |
| Prescriptions | POST A/doctors/prescriptions/{prescription_id}/issue, GET A/patients/me/prescriptions/{prescription_id}/pdf | api/v1/clinical_004 | Android clinical and PDF components | Issuing key and digest checks | C4, M | Verify real authority outside sandbox |
| Consent | POST A/consent/{consent_id}/approve, POST A/consent/{consent_id}/revoke | booking/app | Android and web. Browser API flow | Revocation and new grant tests | W, L, N | Repeat session expiry in UI |
| Encrypted documents | POST /phr/patients/{patient_id}/documents/upload, GET /phr/patients/{patient_id}/documents/{document_id}/download | phr/documents | Android documents_screen.dart, web PHR components | Isolated storage tests. Integrated Vault adapter unavailable | V | Authorize storage, scanner and KMS |
| Doctor calendar | POST A/appointments/doctors, GET A/patients/me/appointments | api/v1/clinical_004 | DoctorAppointmentsPage.tsx and Android components | Clinical grant and ownership scope | C4, M | Multi-client scheduling review |
| Laboratory appointments | POST S/availability, POST S/bookings/{booking}/reschedule | booking/app | PatientBookingPage.tsx and Android | Capacity and rescheduling tests | L, W | Timezone and accessibility review |
| Home collection | PUT S/bookings/{booking}/collector/{worker}, POST S/visits/{booking}/fail | booking/app, booking/home | Field staff and patient components | Restricted visit and retry tests | L | Physical workflow rehearsal |
| Billing and receipts | POST S/bookings/{booking}/invoice, POST S/bookings/{booking}/payment | booking/app | AppointmentDesk.tsx, Windows | Server-calculated invoice and synthetic payment | L, W, D | Real payments blocked |
| Voids and refunds | POST R/branches/{branch_id}/invoices/{invoice_id}/void and /refund | branch_sandbox/app | Partial branch actions | Actor and version checks. Void replay tested | L | Repeat refund UI |
| Inventory | GET A/laboratories/{laboratory_id}/reagents, POST A/laboratories/{laboratory_id}/reagents/consume | api/v1/inventory, booking/app | Main contract, integrated edge read only | Tenant checks in source | Source | Verify stock movement UI and permissions |
| QC binding | POST Q/analyzer-bindings, POST Q/branches/{site}/runs | booking/quality | Web QualityPolicies.tsx, staff read views | Branch-specific synthetic lots only | L, W | Independent lab-approved SOP |
| QC policy | POST Q/policies/{policy}/{stage}, GET Q/decisions | booking/quality | Web policy editor | Independent approval and failing controls | L test_qc_policy_levels_warnings_intervals_and_supersession | Production activation blocked |
| Custody and review | POST S/handoffs, POST S/bench/{barcode}/result | booking/handoffs, booking/bench | Technician and admin workspaces | Named worker and assignment expiration | L, W, D | Hardware validation separate |
| Amendments | POST S/corrections/{order} | booking/corrections | Corrections.tsx, mobile request | Version chain, V1 preservation, independent review | C5, W, M | Approved operating procedures |
| Gateway | POST S/gateway/{machine}/frames, POST S/gateway/worklist/{result}/enter | booking/gateway | Windows staged-result controls, lab-gateway/aarogen_gateway/delivery.py | Scoped machine proof, replay and quarantine | G, D, lab-gateway/tests/test_gateway002.py | Synthetic ASTM and HL7 only |
| Printing | POST S/print/request/{booking}, POST S/print/{job}/{action} | booking/virtual_print | Windows virtual previews | Role and version-specific job checks | D, G, W | No physical printer acceptance |
| Notifications | GET B/mobile/inbox, POST B/mobile/inbox/{notice}/open | booking/mobile | Android inbox and Windows inbox source | Scope and revoke tests | N | Real delivery blocked |
| Preferences | PUT B/mobile/preferences, DELETE B/mobile/devices/{installation} | booking/mobile | Android settings source | Session and device revocation tests | N | Physical device lifecycle |
| Worker | No public route. mobile_notice outbox and app.integration_worker | integration_worker, services/notifications | Background process | Restricted worker, synthetic delivery | I, N | Expired lease and two fresh worker invocations tested. Long-running service and live transport unavailable |
| Sessions | POST A/auth/login, POST A/auth/refresh, DELETE A/auth/sessions/{session_id} | api/v1/auth | All role families | MFA, CSRF and session checks | test_security_001_fix.py, W, D | Physical storage and expiry review |
| Account security | POST A/auth/mfa/verify, GET A/auth/login-history | api/v1/auth | Android and Windows factors, web session | Actual synthetic MFA and revocation | L, W, test_auth004.py | Review recovery procedure |
| Account recovery | POST A/auth/password-reset/request, POST A/auth/password-reset/confirm, POST A/patients/recover | api/v1/auth, api/v1/patients | Android test outbox | Live local contracts passed with synthetic transport | test_android002.py, apps/android/test/live_account_test.dart | Approved messaging unavailable |
| Support | No ticket route confirmed | No dedicated module established | Desktop settings instruction only | No ticket retention or access acceptance | apps/desktop/src/main.tsx | Define support policy and separate scope |
| Operational monitoring | GET A/health, GET A/ready, GET /nest-health | api/v1/health, integration | Operator endpoints, no monitoring console accepted | HTTP smoke, local Nest boundary | I | Live Redis and alerting |
| Audit | GET R/branches/{branch_id}/audit-history | branch_sandbox/app | Branch review source | Tenant-linked audit assertions | B3, L | Audit export and retention review |
| Retention | DELETE /phr/patients/{patient_id}/documents/{document_id} | phr/documents | Document action only | No global legal-retention schedule verified | V, source | Approved policy and deletion rehearsal |
| Backup and replay | No public restore API | tests in backend/tests/integration_restore.py | Operator harness | Populated same-host restore, 14 tables including V1/V2 and both clinical tables | [Replay report](AAROGEN_BACKUP_RESTORE_FULL_ACCEPTANCE.md) | Separate disaster recovery rehearsal |
| Production | No activation contract | core/config, main, integration | Disabled | Negative configuration tests | I | Independent review, authorized infrastructure, providers and clinical approval |

This is a feature and dependency inventory. Lab workflow and policy examples are synthetic. No arithmetic percentage is assigned.
