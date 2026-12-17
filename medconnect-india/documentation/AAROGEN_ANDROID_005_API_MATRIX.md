# ANDROID-005 | API and feature inventory

This inventory refers to the test-only factory in backend/app/booking/app.py and the shared authenticated API. A path in the factory is not approval to publish that route. All paths below concatenate the indicated prefixes. Braces denote route parameters, and UUIDs are validated on the server. Response columns identify the fields used by the client. The referenced models and handlers are authoritative for optional fields.

| Symbol | Exact HTTP prefix |
| --- | --- |
| A | /api/v1 |
| B | /api/v1/lab-booking |
| L | /api/v1/lab-booking/labs/{lab} |
| S | /api/v1/lab-booking/labs/{lab}/branches/{site} |
| K | /api/v1/lab-booking/labs/{lab}/branches/{site}/bookings/{booking} |
| Q | /api/v1/lab-booking/labs/{lab}/quality |
| D | /api/v1/lab-booking/sandbox/laboratories/{lab_id}/branches |
| W | /api/v1/lab-booking/sandbox/laboratories/{lab_id}/branches/{branch_id} |
| C | /api/v1/lab-booking/labs/{lab}/branches/{site}/cases/{order} |

All B, L, S, K, Q, D, W and C routes share the booking middleware's 180 requests per peer per minute, 429 with retry guidance and no-store responses. For protected staff requests the server checks session, live user, lab, membership, session-specific MFA and operation-specific SQL authority. A step-up failure can require reauthentication. Privileged operations retain D7 confirmation where required. Actor and session context is transaction-local. Patient and doctor routes use their own ownership and consent restrictions. Discovery and published catalog routes have separate public availability rules. No additional method-specific throttle or audit event is asserted for reads without one listed. A routes have their original limits and audit hooks, outside the booking middleware.

## Shared and administrative surfaces

| HTTP contract and request | Authorized response and gate | Audit and implementation |
| --- | --- | --- |
| GET A/auth/mfa/status, POST A/auth/mfa/enroll {password}, POST A/auth/mfa/activate or A/auth/mfa/verify {code} | Signed-in user. Enabled, verified and expiry, temporary enrollment data or factor outcome. TOTP or one-time recovery, account attempt lockout | backend/app/api/v1/auth.py, MFA_VERIFIED, MFA_RECOVERY_USED and MFA_FAILED. LabPortal.tsx and lab_workspace.dart |
| POST B/labs/{lab_id}/session/confirm {password} | Same lab and session, valid_seconds 300 | SESSION_CONFIRMED in backend/app/branch_sandbox/integration.py |
| GET L/workspaces?offset=0 | Up to 50 site, branch, code, status, site_verified, membership, owner, assigned, profile, roster, dispatch and branch_admin fields. OWNER or WORKLIST | LAB_WORKSPACES_VIEWED and LAB_STAFF_ACCESS_DENIED. New staff.py and lab_repository.dart |
| GET S/operations | OWNER or delegated branch authority. Optional staff up to 100, branch invoices up to 50, optional handoffs up to 50. Roster and dispatch have independent grants | LAB_OPERATIONS_VIEWED. New mobile projection. Vite LabOwnerDashboardPage.tsx and BranchAdminDashboardPage.tsx use their own contracts |
| POST D {request_uuid, code, display_name, site_evidence_ref, site_verified false, reason} | Verified owner. Returns id, code, INACTIVE status and revision | BRANCH_CREATED. No self-verification. BranchDirectoryCard.tsx and operations.dart |
| POST W/staff-assignments {request_uuid, user_id, approved_role, reason} | Existing staff, owner or current ROSTER_ROUTINE within role limits. Returns membership_id, approved_role | BRANCH_STAFF_ASSIGNED. No invitation or unrestricted elevation |
| POST W/staff-assignments/{membership_id}/revoke, no required body | Verified owner. Updated assignment status | BRANCH_STAFF_REVOKED. Server grant refresh removes access |
| POST W/invoices/{invoice_id}/void {request_uuid, expected_revision, reason} | Current delegated authority, unpaid and zero paid. Returns updated invoice status and revision | INVOICE_VOIDED. No refund. Branch handlers in backend/app/branch_sandbox/app.py |
| GET S/schedule, GET S/catalog?day=YYYY-MM-DD, PUT S/offers {code, price, effective, home, active, per_slot, turnaround_hours} | Owner reads schedule or null. Eligible public catalog returns offers. Owner with fresh confirmation writes an effective offer and receives the saved model | BOOKING_OFFER_UPDATED. Vite ClinicalAdministration.tsx and operations.dart. No package or range editor |
| GET S/booking-statistics | OWNER or BRANCH_PROFILE. Status and only published at and metrics | Custodian publication only. Snapshot privacy test. No live extrapolation |
| GET A/laboratories/{laboratory_id}/reagents | MANAGE_INVENTORY plus staff actor in this sandbox. Reagents, current stock, low-stock flag, lots and expiry at laboratory scope | Shared inventory.py list_reagents. No new write privilege, branch movement or direct consumption |

## Reception, custody and diagnostics

| HTTP contract and request | Authorized response and gate | Audit and clients |
| --- | --- | --- |
| POST S/resolve-card {pid} | PAY and active card. QRResolveRequest to QRResolveResponse with validity, permanent ID, card status and consent requirement. Additional 20 attempts per user per minute | STAFF_QR_SCAN_RESOLUTION, LAB_CARD_RESOLUTION_DENIED. Reuses patients.py. Android health_card_scanner.dart and operations.dart |
| GET S/queue?offset=0&reference=... | PAY. Up to 50 booking snapshots. Optional day, status, health_id filters on server | BOOKING_QUEUE_VIEWED. Vite AppointmentDesk.tsx and Android desk |
| GET K/workflow | RLS-eligible booking. Order ID, payment_status, invoice_id, due, samples, released reports | app.py workflow. No claim of an independent read audit |
| POST K/check-in {health_id}, POST K/no-show {} | PAY. Confirmed booking, verified identity or elapsed no-show window. Returns converted order or booking status | BOOKING_CHECKED_IN and BOOKING_NO_SHOW. Repeated conversion returns the earlier order |
| PUT K/collector/{worker}, GET K/collection-address | PAY assigns a home visit. The current collector obtains address and pin during the allowed window | COLLECTOR_ASSIGNED and COLLECTION_ADDRESS_VIEWED |
| POST K/collect/{barcode} {}, POST K/invoice {}, POST K/payment {request_id, mode, amount} | PAY. Linked sample transition, invoice on checked-in order, validated ReceivePayment record | SAMPLE_COLLECTED, INVOICE_ISSUED, PAYMENT_RECORDED. app.py and api/v1/billing.py |
| GET S/visits, POST S/visits/{booking}/collect {health_id}, /fail {reason} or /handoff {} under the same visit | Assigned collector. Visit metadata, phase and collected sample IDs when applicable | SAMPLE_COLLECTED, HOME_COLLECTION_FAILED, HOME_SPECIMENS_HANDED_OVER. home.py and clinical_work.dart |
| POST S/handoffs {order, receiving_site, worker, purpose, expires}, POST S/handoffs/{handoff}/accept {} | WORK_DISPATCH, fresh confirmation, same lab and eligible worker. Returns named handoff or confirmation | CLINICAL_HANDOFF_PROPOSED and CLINICAL_HANDOFF_ACCEPTED. handoffs.py and operations.dart |
| GET S/bench, POST S/bench/{barcode}/receive {}, POST S/bench/{barcode}/reject {reason} | Current named PROCESS assignment. Sample, order, parameter, observation, source and result state. Receipt returns barcode and status | BOOKING_BENCH_VIEWED and BOOKING_SAMPLE_RECEIVED, shared diagnostic rejection. Vite AssignedClinicalWork.tsx and clinical_work.dart |
| POST S/bench/{barcode}/result {barcode, parameter_code, parameter_name, unit, raw_value, numeric_value?, analyzer_serial?} | Received sample and editable assigned result. Optional serial must be bound. Returns result ID and status | BOOKING_RESULT_ENTERED. bench.py delegates to diagnostics.py |
| POST S/bench/{barcode}/review {result_ids} | Assigned result IDs, server QC and state checks. Returns technical review outcome | RESULTS_REVIEWED. This does not grant SIGN |
| GET Q/policies?site={site}, GET Q/branches/{site}/lots, POST Q/branches/{site}/runs {qc_lot_id, observed_value} | Live scoped quality authority, OPERATE for controls. Policy specs and stages, active bound lots and QC run outcome | BRANCH_QC_RUN. quality.py and QualityPolicies.tsx. Policy writing, transitions, authorization and binding remain independent |
| GET S/review-tasks, GET S/assigned-cases | Current named professional term and VERIFY grant for task metadata. SIGN for actual cases | LAB_REVIEW_TASKS_VIEWED and ASSIGNED_CASES_VIEWED. staff.py and release.py. No mobile signing |
| GET C, GET C/details, POST C/return, POST C/verify, GET C/verified-pdf, GET C/recipient, POST C/release | Workstation only. Explicit results or reason, then verified PDF, recipient, order_id, report_pdf_hash, signature_ed25519 and recipient_public_key on release. Returns signed report metadata | ASSIGNED_CASE_DETAILS_VIEWED, RESULTS_RETURNED_FOR_CORRECTION, RESULTS_VERIFIED, VERIFIED_PDF_PREPARED, REPORT_RELEASED. AssignedClinicalWork.tsx and release.py |

## Cross-client boundaries

- GET B/me and GET B/me/notifications expose patient-owned reservations and notifications. There is no equivalent staff delivery contract in the mounted factory. Staff views refresh operational state. No real SMS or push evidence.
- GET A/patients/me/reports and GET A/patients/reports/{report_id}/encrypted return released metadata and the owned encrypted envelope. GET A/doctors/reports and GET A/doctors/reports/{report_id}/encrypted use current patient authority. GET A/doctors/reports/{report_id}/capsule provides recipient material. POST A/consent/{consent_id}/revoke invalidates further access.
- POST S/doctor-orders is the doctor-specific authoring service. Reception converts an existing booking. It does not assume authority to create a doctor order.
- backend/app/api/v1/clinical_004.py owns POST A/doctors/consultations, PUT A/doctors/consultations/{consultation_id}, POST A/doctors/consultations/{consultation_id}/finalize, POST A/doctors/signing-keys/challenge and POST A/doctors/signing-keys/enroll. POST A/doctors/prescriptions, POST A/doctors/prescriptions/{prescription_id}/prepare-issue and POST A/doctors/prescriptions/{prescription_id}/issue retain consent, version and signature checks.
- GET A/patients/me/consultations, GET A/patients/me/prescriptions and GET A/patients/me/prescriptions/{prescription_id}/pdf expose only permitted records. GET A/doctors/{doctor_id}/availability, POST A/appointments/doctors and GET A/patients/me/appointments use real availability and reservation contracts.
- Vite pages above are under frontend-vite/src/pages/lab. The Next.js frontend/src/app/lab/page.tsx and frontend/e2e/lab002-browser.mjs are distinct. Browser acceptance runs Vite. Android feature files above are under apps/android/lib/features/lab.

For each row, required checks are valid role, invalid role, revoked or expired membership, wrong site and tenant where applicable, invalid transition and repeat submission for writes. [Acceptance](AAROGEN_ANDROID_005_E2E_REPORT.md) and [tests](AAROGEN_ANDROID_005_TEST_REPORT.md) distinguish the executed subset. Independent hardware, notification transport, stock mutation, professional credentials, enrollment and privileged workflow reviews remain open.
