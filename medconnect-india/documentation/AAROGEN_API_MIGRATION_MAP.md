# API, model and route migration map

Snapshot for revision 0019. FastAPI owns production traffic. The loopback NestJS service implements health and a read-only current-user profile. All other Nest targets below are proposed. The contract keeps existing public paths while calls to duplicated patient/laboratory mounts are inventoried.

## HTTP operations

| FastAPI method and path | NestJS target | Status |
| --- | --- | --- |
| GET `/` | Same method and path | NOT_STARTED |
| POST `/api/v1/auth/login` | Same method and path | NOT_STARTED |
| GET `/api/v1/auth/login-history` | Same method and path | NOT_STARTED |
| POST `/api/v1/auth/logout` | Same method and path | NOT_STARTED |
| GET `/api/v1/auth/me` | Same method and path with authenticated, nullable patient and doctor X25519 public metadata | See AUTH-003 verification |
| POST `/api/v1/auth/password-reset/confirm` | Same method and path | NOT_STARTED |
| POST `/api/v1/auth/password-reset/request` | Same method and path | NOT_STARTED |
| POST `/api/v1/auth/refresh` | Same method and path | NOT_STARTED |
| POST `/api/v1/auth/register` | Same method and path | NOT_STARTED |
| GET `/api/v1/auth/sessions` | Same method and path | NOT_STARTED |
| DELETE `/api/v1/auth/sessions/{session_id}` | Same method and path | NOT_STARTED |
| POST `/api/v1/consent` | Same method and path | NOT_STARTED |
| POST `/api/v1/consent/break-glass` | Same method and path | NOT_STARTED |
| GET `/api/v1/consent/me` | Same method and path | NOT_STARTED |
| GET `/api/v1/consent/me/history` | Same method and path | NOT_STARTED |
| POST `/api/v1/consent/{consent_id}/approve` | Same method and path | NOT_STARTED |
| POST `/api/v1/consent/{consent_id}/capsules` | Same method and path | NOT_STARTED |
| POST `/api/v1/consent/{consent_id}/reject` | Same method and path | NOT_STARTED |
| POST `/api/v1/consent/{consent_id}/revoke` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/clinical-entries` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/clinical-entries` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/consent-requests` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/consent-requests` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/consents/{consent_id}/catalog` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/encryption-key` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/encryption-key/challenge` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/encryption-key/revoke` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/laboratories` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/me` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/notifications` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/patients` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/profile/enroll` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/reports` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/reports/{report_id}/capsule` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/reports/{report_id}/encrypted` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/test-orders` | Same method and path | NOT_STARTED |
| GET `/api/v1/doctors/verification-queue` | Same method and path | NOT_STARTED |
| POST `/api/v1/doctors/{doctor_id}/verification` | Same method and path | NOT_STARTED |
| GET `/api/v1/health` | Same method and path | TESTED (isolated) |
| GET `/api/v1/laboratories` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/card` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/demo-generate-report` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/lookup` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/me/profile` | Same method and path | NOT_STARTED |
| PUT `/api/v1/laboratories/me/profile` | Same method and path | NOT_STARTED |
| PUT `/api/v1/laboratories/me/public-key` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/me/reports` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/me/test-orders` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/otp/request` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/otp/verify` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/qr/resolve` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/recover` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/register` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/reports/{report_id}/encrypted` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/sharing-laboratories` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/billing` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/billing/collections` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/billing/expenses` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/billing/expenses` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/billing/invoices` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/billing/invoices/{invoice_id}/cancel` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/billing/invoices/{invoice_id}/payments` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/catalog` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/catalog` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/catalog/profiles` | Same method and path | NOT_STARTED |
| PATCH `/api/v1/laboratories/{laboratory_id}/catalog/{item_id}` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/critical-alerts` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/critical-alerts/{alert_id}/acknowledge` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/dashboard-summary` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/members` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/members` | Same method and path | NOT_STARTED |
| PATCH `/api/v1/laboratories/{laboratory_id}/members/{target_user_id}` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/operations` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/orders` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/orders/{order_id}/entry` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/orders/{order_id}/recipient` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/orders/{order_id}/verified-pdf` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/patients` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/patients` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/patients/{patient_id}` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/qc/lots` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/qc/lots` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/qc/lots/{qc_lot_id}/runs` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/qc/runs` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/reagents` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/reagents` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/reagents/consume` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/reagents/{reagent_id}/lots` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/released-reports` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/reports/sign` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/resources` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/resources` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/resources/{resource_id}` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/results/ingest` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/results/review` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/results/verify` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/results/{result_id}/clear-draft` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/samples` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/samples/{barcode}/collect` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/samples/{barcode}/receive` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/samples/{barcode}/reject` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/signing-keys/enroll` | Same method and path | NOT_STARTED |
| POST `/api/v1/laboratories/{laboratory_id}/signing-keys/{key_id}/revoke` | Same method and path | NOT_STARTED |
| GET `/api/v1/laboratories/{laboratory_id}/worklist` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/card` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/demo-generate-report` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/lookup` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/me/bills` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/me/booking/{laboratory_id}` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/me/booking/{laboratory_id}` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/me/medical-history` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/me/profile` | Same method and path | NOT_STARTED |
| PUT `/api/v1/patients/me/profile` | Same method and path | NOT_STARTED |
| PUT `/api/v1/patients/me/public-key` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/me/reports` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/me/test-orders` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/otp/request` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/otp/verify` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/qr/resolve` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/recover` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/register` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/reports/{report_id}/encrypted` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/sharing-laboratories` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/{laboratory_id}/patients` | Same method and path | NOT_STARTED |
| POST `/api/v1/patients/{laboratory_id}/patients` | Same method and path | NOT_STARTED |
| GET `/api/v1/patients/{laboratory_id}/patients/{patient_id}` | Same method and path | NOT_STARTED |

## Database models

Each Prisma model below maps to the existing table with the same name. Some finance tables have SQL handlers and no SQLAlchemy model. Alembic retains responsibility for the policies, grants, checks and triggers. No duplicate patient or finance schema is provisioned.

| SQLAlchemy model or existing owner | PostgreSQL table / Prisma model |
| --- | --- |
| Alembic / SQL | `alembic_version` |
| AuditEvent | `audit_events` |
| ClinicalEntry | `clinical_entries` |
| ConsentGrant | `consent_grants` |
| DiagnosticReport | `diagnostic_reports` |
| DoctorEncryptionKey | `doctor_encryption_keys` |
| DoctorKeyChallenge | `doctor_key_challenges` |
| DoctorReportKeyCapsule | `doctor_report_key_capsules` |
| GlobalPatient | `global_patients` |
| IPRateLimit | `ip_rate_limits` |
| Alembic / SQL | `lab_expenses` |
| Alembic / SQL | `lab_invoice_voids` |
| Alembic / SQL | `lab_invoices` |
| LabPatientRecord | `lab_patient_records` |
| Alembic / SQL | `lab_payments` |
| Laboratory | `laboratories` |
| LaboratoryMembership | `laboratory_memberships` |
| LaboratoryResource | `laboratory_resources` |
| OTPVerification | `otp_verifications` |
| PathologistSigningKey | `pathologist_signing_keys` |
| PatientRecoveryEvent | `patient_recovery_events` |
| QualityControlLot | `qc_lots` |
| QualityControlRun | `qc_runs` |
| ReagentItem | `reagent_items` |
| ReagentLot | `reagent_lots` |
| RefreshToken | `refresh_tokens` |
| ReportKeyCapsule | `report_key_capsules` |
| Sample | `samples` |
| Alembic / SQL | `system_metadata` |
| TestCatalog | `test_catalog` |
| TestOrder | `test_orders` |
| TestResult | `test_results` |
| UserSession | `user_sessions` |
| User | `users` |

## Authentication behavior

| Current FastAPI / Next behavior | Required NestJS / Vite equivalent | Status |
| --- | --- | --- |
| Access cookie or bearer plus live session lookup | Validate the same token, allowed algorithm, user, session owner, expiry and revocation on every protected route. | TESTED on Nest profile and internal tenant reader |
| Cookie write requires matching CSRF cookie and header | Existing FastAPI issues cookies. The Nest validator checks unsafe cookie requests and the profile is a safe GET. | Validator TESTED, writes and browser routing remain on FastAPI |
| Tenant/role checks followed by transaction-local PostgreSQL context | Match current active lab membership and operation permission before setting context on the Prisma transaction. | TESTED on synthetic RLS reads, explicit branch scope denied |
| Report consent, identity binding and recipient capsules | Recheck scope, expiry, revocation, doctor verification and recipient on each access. | NOT_STARTED |

## Browser routes

Each row gives the current Next.js public URL and intended React Router path. Dynamic segment syntax follows each router. The public brand, navigational roles and deep links must survive the port. Vite routing is NOT_STARTED.

| Next.js | Vite / React Router target |
| --- | --- |
| `/` | `/` |
| `/about` | `/about` |
| `/admin` | `/admin` |
| `/admin/analytics` | `/admin/analytics` |
| `/admin/audit-logs` | `/admin/audit-logs` |
| `/admin/compliance` | `/admin/compliance` |
| `/admin/configuration` | `/admin/configuration` |
| `/admin/dashboard` | `/admin/dashboard` |
| `/admin/doctor-verification` | `/admin/doctor-verification` |
| `/admin/laboratory-verification` | `/admin/laboratory-verification` |
| `/admin/modules` | `/admin/modules` |
| `/admin/notifications` | `/admin/notifications` |
| `/admin/organizations` | `/admin/organizations` |
| `/admin/roles-permissions` | `/admin/roles-permissions` |
| `/admin/security` | `/admin/security` |
| `/admin/settings` | `/admin/settings` |
| `/admin/subscriptions` | `/admin/subscriptions` |
| `/admin/support` | `/admin/support` |
| `/admin/system-health` | `/admin/system-health` |
| `/admin/users` | `/admin/users` |
| `/contact` | `/contact` |
| `/dashboard/collection` | `/dashboard/collection` |
| `/dashboard/doctor` | `/dashboard/doctor` |
| `/dashboard/doctor/access-history` | `/dashboard/doctor/access-history` |
| `/dashboard/doctor/clinical-notes` | `/dashboard/doctor/clinical-notes` |
| `/dashboard/doctor/consultations` | `/dashboard/doctor/consultations` |
| `/dashboard/doctor/diagnosis` | `/dashboard/doctor/diagnosis` |
| `/dashboard/doctor/find-patient` | `/dashboard/doctor/find-patient` |
| `/dashboard/doctor/notifications` | `/dashboard/doctor/notifications` |
| `/dashboard/doctor/patient-requests` | `/dashboard/doctor/patient-requests` |
| `/dashboard/doctor/patients` | `/dashboard/doctor/patients` |
| `/dashboard/doctor/prescriptions` | `/dashboard/doctor/prescriptions` |
| `/dashboard/doctor/profile` | `/dashboard/doctor/profile` |
| `/dashboard/doctor/reports` | `/dashboard/doctor/reports` |
| `/dashboard/doctor/settings` | `/dashboard/doctor/settings` |
| `/dashboard/doctor/test-orders` | `/dashboard/doctor/test-orders` |
| `/dashboard/doctor/verification` | `/dashboard/doctor/verification` |
| `/dashboard/lab-admin` | `/dashboard/lab-admin` |
| `/dashboard/lab-admin/billing` | `/dashboard/lab-admin/billing` |
| `/dashboard/lab-admin/equipment` | `/dashboard/lab-admin/equipment` |
| `/dashboard/lab-admin/inventory` | `/dashboard/lab-admin/inventory` |
| `/dashboard/lab-admin/orders` | `/dashboard/lab-admin/orders` |
| `/dashboard/lab-admin/patients` | `/dashboard/lab-admin/patients` |
| `/dashboard/lab-admin/profile` | `/dashboard/lab-admin/profile` |
| `/dashboard/lab-admin/quality-control` | `/dashboard/lab-admin/quality-control` |
| `/dashboard/lab-admin/samples` | `/dashboard/lab-admin/samples` |
| `/dashboard/lab-admin/staff` | `/dashboard/lab-admin/staff` |
| `/dashboard/lab-admin/tests` | `/dashboard/lab-admin/tests` |
| `/dashboard/pathologist` | `/dashboard/pathologist` |
| `/dashboard/pathologist/digital-signature` | `/dashboard/pathologist/digital-signature` |
| `/dashboard/pathologist/notifications` | `/dashboard/pathologist/notifications` |
| `/dashboard/pathologist/pending-reviews` | `/dashboard/pathologist/pending-reviews` |
| `/dashboard/pathologist/quality-control` | `/dashboard/pathologist/quality-control` |
| `/dashboard/pathologist/released-reports` | `/dashboard/pathologist/released-reports` |
| `/dashboard/pathologist/report-verification` | `/dashboard/pathologist/report-verification` |
| `/dashboard/pathologist/result-review` | `/dashboard/pathologist/result-review` |
| `/dashboard/printing-partner` | `/dashboard/printing-partner` |
| `/dashboard/printing-partner/analytics` | `/dashboard/printing-partner/analytics` |
| `/dashboard/printing-partner/deliveries` | `/dashboard/printing-partner/deliveries` |
| `/dashboard/printing-partner/documents` | `/dashboard/printing-partner/documents` |
| `/dashboard/printing-partner/invoices` | `/dashboard/printing-partner/invoices` |
| `/dashboard/printing-partner/jobs` | `/dashboard/printing-partner/jobs` |
| `/dashboard/printing-partner/messages` | `/dashboard/printing-partner/messages` |
| `/dashboard/printing-partner/notifications` | `/dashboard/printing-partner/notifications` |
| `/dashboard/printing-partner/profile` | `/dashboard/printing-partner/profile` |
| `/dashboard/printing-partner/quality-control` | `/dashboard/printing-partner/quality-control` |
| `/dashboard/printing-partner/queue` | `/dashboard/printing-partner/queue` |
| `/dashboard/printing-partner/requests` | `/dashboard/printing-partner/requests` |
| `/dashboard/printing-partner/services` | `/dashboard/printing-partner/services` |
| `/dashboard/printing-partner/settings` | `/dashboard/printing-partner/settings` |
| `/dashboard/receptionist` | `/dashboard/receptionist` |
| `/dashboard/receptionist/billing` | `/dashboard/receptionist/billing` |
| `/dashboard/receptionist/notifications` | `/dashboard/receptionist/notifications` |
| `/dashboard/receptionist/orders/create` | `/dashboard/receptionist/orders/create` |
| `/dashboard/receptionist/patient-registration` | `/dashboard/receptionist/patient-registration` |
| `/dashboard/receptionist/patients` | `/dashboard/receptionist/patients` |
| `/dashboard/receptionist/sample-collection` | `/dashboard/receptionist/sample-collection` |
| `/dashboard/receptionist/test-selection` | `/dashboard/receptionist/test-selection` |
| `/dashboard/supplier` | `/dashboard/supplier` |
| `/dashboard/supplier/analytics` | `/dashboard/supplier/analytics` |
| `/dashboard/supplier/categories` | `/dashboard/supplier/categories` |
| `/dashboard/supplier/deliveries` | `/dashboard/supplier/deliveries` |
| `/dashboard/supplier/inventory` | `/dashboard/supplier/inventory` |
| `/dashboard/supplier/invoices` | `/dashboard/supplier/invoices` |
| `/dashboard/supplier/messages` | `/dashboard/supplier/messages` |
| `/dashboard/supplier/notifications` | `/dashboard/supplier/notifications` |
| `/dashboard/supplier/orders` | `/dashboard/supplier/orders` |
| `/dashboard/supplier/products` | `/dashboard/supplier/products` |
| `/dashboard/supplier/profile` | `/dashboard/supplier/profile` |
| `/dashboard/supplier/quotations` | `/dashboard/supplier/quotations` |
| `/dashboard/supplier/requests` | `/dashboard/supplier/requests` |
| `/dashboard/supplier/settings` | `/dashboard/supplier/settings` |
| `/dashboard/technician` | `/dashboard/technician` |
| `/dashboard/technician/entry` | `/dashboard/technician/entry` |
| `/dashboard/technician/equipment` | `/dashboard/technician/equipment` |
| `/dashboard/technician/notifications` | `/dashboard/technician/notifications` |
| `/dashboard/technician/result-entry` | `/dashboard/technician/result-entry` |
| `/dashboard/technician/sample-receiving` | `/dashboard/technician/sample-receiving` |
| `/dashboard/technician/test-processing` | `/dashboard/technician/test-processing` |
| `/dashboard/technician/worklist` | `/dashboard/technician/worklist` |
| `/faq` | `/faq` |
| `/lab` | `/lab` |
| `/login` | `/login` |
| `/patient` | `/patient` |
| `/patient/bills` | `/patient/bills` |
| `/patient/booking` | `/patient/booking` |
| `/patient/consent` | `/patient/consent` |
| `/patient/digital-card` | `/patient/digital-card` |
| `/patient/doctors` | `/patient/doctors` |
| `/patient/health-id` | `/patient/health-id` |
| `/patient/medical-history` | `/patient/medical-history` |
| `/patient/notifications` | `/patient/notifications` |
| `/patient/profile` | `/patient/profile` |
| `/patient/recover` | `/patient/recover` |
| `/patient/reports` | `/patient/reports` |
| `/patient/security` | `/patient/security` |
| `/patient/share-records` | `/patient/share-records` |
| `/patient/test-history` | `/patient/test-history` |
| `/platform` | `/platform` |
| `/privacy` | `/privacy` |
| `/register` | `/register` |
| `/reset-password` | `/reset-password` |
| `/services` | `/services` |
| `/terms` | `/terms` |
