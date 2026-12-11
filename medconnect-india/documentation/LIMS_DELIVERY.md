# AAROGEN LIMS delivery and acceptance

## 7 December 2026 verification and performance update

1. **Previously completed work verified.** The isolated PostgreSQL integration test starts with a patient account and laboratory record, books the test from the patient endpoint, verifies the stored order and locked price, issues and pays the invoice, collects a barcoded sample, rejects it and collects its replacement. It saves and reviews a result, verifies the result as a pathologist, renders and signs the PDF, decrypts it as the patient, retains earlier report versions after an amendment, and decrypts the shared PDF as the doctor after explicit consent. The same test then revokes consent and confirms that the doctor can no longer retrieve the report key.
2. **Newly completed work.** Patient, doctor and lab screens request only the collections they display. The doctor portal can load independent data in parallel. The lab home loads role-filtered counts through `GET /api/v1/laboratories/{id}/dashboard-summary`. Report lists project metadata and test for key-capsule existence without loading capsule rows. The production container configuration persists legacy report files in a separate volume and excludes local report data from the image.
3. **Remaining work.** The original laboratory screenshots were unavailable to verify the exact screen comparison. Live SMS, SMTP, external NMC/HPR verification, physical analyzer and printer acceptance, approved clinical ranges and site-specific report templates still need production inputs. Read markers for doctor and patient notifications are session-based. Case entry supports microbiology findings and negative results. A dedicated antimicrobial susceptibility matrix and gateway settlement/refunds are separate gaps. Deployment and restore must be tested with production-equivalent keys and storage.
4. **Fixed bugs.** Consent history and notifications filter by owner before applying the result limit. The doctor feed resolves older revocation events through the consent record. The health endpoint responds with HTTP 503 when PostgreSQL is unavailable. In-place session refresh avoids replacing the open screen. The patient dashboard counts reports with patient vault keys using the report API's capsule indicator. Browser regression verifies that the patient profile loads its own data without requesting the reports or audit feed. Git now includes the frontend `src/lib` directory in its untracked-file inventory so its API, authentication, routing and vault code can be added to the repository.
5. **Backend test results.** 80 tests passed against a separate PostgreSQL database including booking, finance, specimens, results, QC, encrypted PDF access and audit. The full clinical test checks key persisted order and report fields in PostgreSQL and checks the other workflow transitions through the API.
6. **Frontend build results.** TypeScript passed and Next.js generated 127 pages. Five local requests per route produced median time to first byte of 7 ms for home, 5 ms for login and 5 ms for the patient page shell on the standalone build. Warm development medians were 338 ms, 213 ms and 264 ms on the same machine. These are local page-response measurements. The lab browser check separately measured 950 ms from login submit to visible counts, with one lab API request.
7. **Browser test results.** Seven Playwright scenarios passed against the standalone build and isolated backend, covering login and reload, role routing, patient permissions and reports, consent key sharing and responsive layouts from 360 to 1440 px. A separate browser check signed in to the lab-admin dashboard and verified the count request.
8. **Security test results.** The backend suite covered cross-tenant access denial, RLS through the restricted database role, CSRF, locked sessions, report decryption authorization, consent revocation and emergency-access rules. The production npm registry audit reported zero known findings for the current lockfile. An encrypted archive was restored into a separate empty QA database and checked for clinical records, billing records and fail-closed RLS. Docker YAML was parsed and volume wiring checked. A running Docker and public TLS deployment, Python/container dependency scanning, and independent security review still require acceptance.
9. **Database migration status.** Windows development database `medconnect_db` and the isolated QA database migrated to `0018_audit_inbox_indexes`. The migration adds three audit feed indexes. The running database service stores its files under `C:\Program Files\PostgreSQL\18\data`. Setup and data locations are documented in the [README](../README.md#database-and-files).
10. **Production deployment requirements.** Provide TLS certificates and production secrets, configure Twilio and SMTP, protect and back up PostgreSQL and the legacy report volume, keep the recovery keys separately, and test provider delivery, hardware and recovery before going live. The production Compose file keeps PostgreSQL on the internal network. The local Windows PostgreSQL service currently listens on all IPv4 addresses, so a production host must restrict database access to the backend network.

## Earlier delivery milestone

6 December 2026 · Local PostgreSQL development deployment

## Audit and delivery phases

| Phase | Implementation and evidence |
|---|---|
| 1 · Repository audit | [Baseline feature and handler inventory](LIMS_IMPLEMENTATION_AUDIT.md). The initial 94-path inventory predates billing and the other additions below. |
| 2 · Backend | Reused tenant authorization, the diagnostic order service, the reporting key infrastructure and the existing clinical workflow. Added self-booking, package expansion, booking-time price snapshots, invoices, receipts, expenses, daily collection summaries, specimen recollection, print-ready verified PDFs, amendments, clinical alerts and report search. |
| 3 · Database | Additive Alembic migrations 0011 through 0017. New financial tables enforce tenant row-level security. Unique order/invoice, invoice/payment reference and rejected/replacement sample relationships protect retries. Financial records and signed report versions retain their history. |
| 4 · Frontend | Added an order-level pathology and microbiology entry sheet, draft clearing and per-result edit controls. Connected role-specific forms and worklists to the API. Added patient booking and bill history, lab invoice and receipt printing, catalog packages and rates, collection-only login, QC chart, critical alert acknowledgement, inventory entry, laboratory operations and released-report search. |
| 5 · Clinical workflow | The full clinical integration test follows one patient, order, invoice and payment through collection, rejection/recollection, results, critical alert acknowledgement, review, verification, PDF generation, encryption, release, amendment, consented doctor decryption and revocation. |
| 6 · Verification | 79 backend tests passed against isolated PostgreSQL. Seven Playwright scenarios passed. A separate browser exercise covered patient intake, catalog creation, patient self-booking, invoice issue, UPI payment entry, patient receipt, order collection, sample tracking, QC runs, chart and expense entry. Production frontend build generated 127 pages. |
| 7 · Local release | Local service health and database connectivity were checked through the frontend. The production acceptance conditions below still require a deployed environment, lab-approved material and institutional providers. |

## Changed files and APIs

The implementation retained the existing Next.js, FastAPI and PostgreSQL architecture. Source paths below are relative to the project root.

| Area | Key new files | Existing files changed | API examples under /api/v1 |
|---|---|---|---|
| Login, identity, vault | backend/app/services/reset_mail.py, frontend/src/components/AccountSessions.tsx | backend/app/api/deps.py, backend/app/services/auth_service.py, backend/app/api/v1/auth.py, frontend/src/lib/auth-context.tsx, frontend/src/lib/api.ts | auth/login, auth/refresh, auth/sessions, auth/login-history |
| Patient and doctor | backend/app/api/v1/clinical_entries.py, backend/app/models/clinical_entry.py, frontend/src/app/patient/booking/page.tsx, frontend/src/app/patient/bills/page.tsx | backend/app/api/v1/patients.py, backend/app/api/v1/doctors.py, backend/app/api/v1/consent.py, frontend/src/features/patient, frontend/src/features/doctor | patients/me/booking/{lab}, patients/me/bills, patients/me/test-orders, doctors/clinical-entries, doctors/test-orders |
| Lab operations | backend/app/api/v1/billing.py, backend/app/services/reference_intervals.py, frontend/src/features/laboratory/shared/BillingView.tsx, frontend/src/features/laboratory/shared/LabNotificationFeed.tsx, frontend/src/app/dashboard/collection/page.tsx, frontend/src/app/dashboard/technician/entry/page.tsx, frontend/src/app/dashboard/pathologist/released-reports/page.tsx | backend/app/api/v1/diagnostics.py, backend/app/api/v1/inventory.py, backend/app/api/v1/qc.py, frontend/src/features/laboratory, frontend/src/lib/navigation.ts | laboratories/{lab}/billing, /billing/invoices, /payments, /billing/expenses, /operations, /orders/{id}/entry, /results/{id}/clear-draft, /catalog/profiles, /samples/{barcode}/reject, /orders/{id}/verified-pdf, /reports/sign, /released-reports, /critical-alerts |
| Recovery and QA | backend/tools/lab_backup.py, backend/tests/test_lab_billing.py, backend/tests/test_reference_intervals.py, backend/tests/test_portal_handoff.py | backend/tests/test_clinical_core.py, backend/tests/test_doctor_key_rewrapping.py, frontend/e2e/medconnect-security.spec.ts, frontend/playwright.config.ts, backend/aarogen_openapi.json | See the [current complete API contracts](../backend/aarogen_openapi.json). |
| Setup and UI | backend/alembic/versions/0011_portal_account.py through 0017_invoice_cancellation.py | README.md, environment examples, Docker Compose, frontend/src/app/page.tsx, frontend/src/app/(auth)/login/page.tsx and register/page.tsx | Same-origin frontend proxy, session cookies and restricted DB roles. The current schema contains 126 operations on 112 paths. |

## Verified corrections

- New and returning doctor and laboratory users enter the correct workspace. Staff without a membership see the access request instructions. Registration does not grant clinical or administrator permissions.
- Patient profile changes persist encrypted. An unverified phone number cannot claim an existing patient identity.
- Lab patient intake sends the expected API fields. Sample and result actions wait for the database response.
- Clinical worklists require clinical permissions. An inactive laboratory membership cannot authorize access.
- Reports require verified results and a pathologist signing key. Doctor access checks consent scope, expiry, revocation, credentials and report key. Amended documents retain the signed originals.
- A receipt retry cannot double-charge the invoice. An overpayment is rejected. Cancellations retain the unpaid invoice and cancellation reason. Prices already captured on an order survive subsequent rate changes.
- The patient and laboratory use recorded rates and supplied tax amounts. Staff choose the applicable tax. Cash, UPI, card and bank payments record collections received outside the application.
- Reference ranges are supplied by the laboratory. Stratified ranges use the lab-recorded birth date and gender. Missing or ambiguous matches produce an unassessed result.

## Database and backup

The migration sequence adds user workspace and encrypted profile fields, clinical entries, booked price snapshots, invoices and payments, rejection/recollection links, expenses, package composition, captured reference limits and remarks, and an immutable invoice cancellation record. Legacy orders without historical price snapshots are excluded from automatic invoicing.

The backup utility encrypts the PostgreSQL dump and legacy encrypted report files together using AES-GCM. Use protected local temporary storage, PostgreSQL client executables on PATH and a dedicated backup key in AAROGEN_BACKUP_KEY. Configure libpq through PGHOST, PGPORT, PGUSER, PGDATABASE and a protected credential file. The backup account must be able to read all tenant data.

```text
python tools/lab_backup.py backup archive.aab --reports data/reports
python tools/lab_backup.py restore archive.aab --reports recovered-reports
```

For restore, point PGDATABASE at a newly provisioned empty database with the expected roles available. An isolated restore drill checked user and financial record counts and forced RLS. Preserve production tenant encryption keys separately with the backup key. Losing a patient's private vault key affects access to their encrypted PDFs.

## Security verification

The frontend production dependency audit originally flagged the PostCSS copy bundled under Next.js. The Next.js dependency now resolves to PostCSS 8.5.33. The registry audit of the updated production lockfile returned zero known findings. A deployment-specific Python/container dependency scan and independent security review remain outstanding.

## Outstanding acceptance

- Production SMTP and SMS credentials, real delivery and the institution's doctor-registry review process. Local SMTP is unconfigured and SMS uses the mock provider.
- Lab-approved clinical reference data and case-by-case validation of age/sex ranges, unit conventions, microbiology text entry, report layout, signatures and print output. The attached instruction described three reference screens. Their original screenshots were unavailable for visual acceptance.
- Hardware acceptance with the actual analyzer and barcode/report printers, restore rehearsal using production key escrow, production TLS/hosting configuration and operational monitoring.
- The microbiology bench supports negative results and remarks. Dedicated organism-by-antibiotic grids, configurable branded clinical print templates, and visual matching against the original reference screenshots remain outside the verified release. The order-level result grid supports saved drafts, clearing an unreviewed entry with a reason, opening prior values and a negative-result option. Paid-invoice refunds and online gateway settlement require additional implementation if the laboratory needs them. Financial collection recording works with cash, UPI, card and bank modes.
- No customer records were deleted. Existing ancillary portals and historical clinical entries were retained. Doctor verification is an independently reviewed administrative action.
