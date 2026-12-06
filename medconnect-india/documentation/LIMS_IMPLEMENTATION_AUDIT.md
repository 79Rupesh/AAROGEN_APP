# Diagnostic laboratory implementation audit

Baseline after the portal fixes and before the master-instruction implementation phase. Repository examined on 6 December 2026. Acceptance applies to the local build only.

## Workflow findings

| Capability | Findings | API module under backend/app/api/v1 | Model under backend/app/models | Frontend under frontend/src/features | Tests under backend/tests/test_* |
|---|---|---|---|---|---|
| Patient registration, mobile verification, OTP, permanent ID, recovery, card and QR | Implemented locally. Email sign-in, OTP service and QR routes exist. Live SMS delivery requires Twilio credentials. | patients; auth | patient, user | patient; (auth)/register | phase5_patient_identity; critical_security_verification |
| Patient profile, clinical history and sample tracking | Implemented. Sensitive optional details and doctor-authored entries are encrypted. Tracking is limited to the linked identity. | patients; clinical_entries | clinical_entry, patient | patient | portal_handoff |
| Patient booking, test selection, bills, payments and dues | Missing patient self-booking, invoice, payment and receipt APIs and screens at this baseline. Staff and verified clinicians can place orders. | diagnostics; clinical_entries | diagnostic | patient; laboratory | clinical_core; portal_handoff |
| Patient reports, viewing, downloads and doctor sharing | Implemented for enrolled vaults. Verified signature and PDF digest, explicit approval and revocation. Offline copies previously downloaded cannot be recalled. | patients; consent; doctors | consent, diagnostic | patient; doctor | doctor_key_rewrapping; patient_decryption |
| Doctor enrollment, profile, verification, notifications and patient discovery | Registry reference reviewed independently by a platform admin. Consent request accepts a permanent ID. Notifications are derived. Registry API, document upload and persistent read state are missing. | doctors; consent | user, consent, audit | doctor; platform-admin | doctor_portal_and_consent; portal_handoff |
| Doctor report history, authorized patient list and follow-up | Scoped report history, scoped access and consented clinical notes exist. No separate appointment scheduler is needed for this diagnostic scope. | doctors; clinical_entries | clinical_entry, diagnostic, consent | doctor | doctor_key_rewrapping; portal_handoff |
| Laboratory login, dashboard, patient registration, search and profile | Four lab roles exist. Receptionist handles collection. A dedicated collection-only role and full patient detail editing are missing. | laboratories; patients | laboratory, patient | laboratory | rbac; clinical_core |
| Catalog, rates, departments and packages | Single tests have code, department, specimen, price and JSON limits. Dedicated test groups, packages, profile-to-test mappings and rate history are missing. | diagnostics | diagnostic | laboratory/shared/LabCatalogView.tsx | clinical_core |
| Billing, payments, expenses and management reports | Billing pages currently display unavailable notices. No lab financial ledger, bills, frozen prices, receipts, discounts, tax, outstanding balances, expenses, day collection or revenue report at this baseline. Supplier and printing screens belong to other portals. | diagnostics | diagnostic | ../app/dashboard/lab-admin/billing; ../app/dashboard/receptionist/billing | no financial integration tests |
| Sample collection, barcodes, tracking and recollection | Collection, receipt, tenant sample list and patient tracking work. Rejection status exists. Reasoned rejection and traceable replacement-barcode workflows are missing. | diagnostics; patients | diagnostic | laboratory; patient | clinical_core; portal_handoff |
| Pathology, microbiology and other bench departments | Generic result entry, units, numeric flags, review and verification exist. No dedicated microbiology culture/negative-result form, profile grid, persisted remarks, explicit draft editor or complete report-entry screen matching the reference. | diagnostics | diagnostic | laboratory/technician; laboratory/pathologist | clinical_core |
| Reference ranges and critical notifications | Backend evaluates lab-configured numeric low/high and panic limits. Age/sex range selection and durable critical alert acknowledgement need implementation and lab-approved reference data. | diagnostics | diagnostic | laboratory | clinical_core |
| Report production, signing, history, amendments, search and printing | Pathologist releases encrypted signed PDFs and a PDF generator exists. New lab release accepts a supplied PDF. Automatic production PDF from verified items, searchable report-list columns/date filters, two print templates and versioned amendment workflow are incomplete. | diagnostics; patients; doctors | diagnostic, consent | laboratory/pathologist; patient | clinical_core; report_generator; patient_decryption |
| Inventory and QC | Reagents, lots, consumption, QC lots, historical runs and Westgard rules exist. Stock and QC are visible in the lab UI. Maintained lab portal lacks a verified Levey-Jennings chart and complete inventory editing. | inventory; qc | inventory, qc | laboratory/shared/LabInventoryResourcesQcView.tsx | inventory_and_consent; bom_consumption; qc_and_westgard |
| Access controls, encryption, sessions and audit | Runtime role isolation, encryption, consent, signature verification, revocation, CSRF checks and audit events tested locally. Production keys, TLS setup, external messaging, encrypted backup and restore drill have no verified deployment evidence. | auth; consent; diagnostics | auth, audit, consent | ../lib/api.ts; ../lib/auth-context.tsx | multitenant_rls; rbac; audit_remediation |

## Verification and known failures

77 backend tests passed on a separate migrated PostgreSQL database. Seven Playwright scenarios passed against the standalone build, including login persistence, returning doctor/staff routing, consent, responsive layout and encrypted sharing. Browser checks also exercised lab patient intake, catalog creation, order entry, barcode collection, sample tracking and QC lot/run entry. The Next.js build completed type checking and static page generation. Live provider delivery, physical analyzers/printers, production restore and a full bill-to-report acceptance test remain unverified.

Corrected failures include role routing, phone payload mismatch, clinical authorization, session revocation, unbacked lab workbench actions and narrow-screen navigation overflow. Other failures above are recorded as missing or partial capabilities. A route declaration or a frontend source match is not evidence of end-to-end coverage.

## Database and deployment

Alembic migrations live in backend/alembic/versions. Revisions 0011 and 0012 add encrypted profile details, workspace choice, encrypted report payloads, clinical consent and forced-RLS clinical entries. Container configuration is in infrastructure/docker. No production deployment was exercised.

Tables in the audited model registry: audit_events, clinical_entries, consent_grants, diagnostic_reports, doctor_encryption_keys, doctor_key_challenges, doctor_report_key_capsules, global_patients, ip_rate_limits, lab_patient_records, laboratories, laboratory_memberships, laboratory_resources, otp_verifications, pathologist_signing_keys, patient_recovery_events, qc_lots, qc_runs, reagent_items, reagent_lots, refresh_tokens, report_key_capsules, samples, test_catalog, test_orders, test_results, user_sessions, users.

## HTTP inventory

Each operation below identifies the actual handler, its declared dependencies and its body schema when applicable. Permission enforcement for tenant routes is centralized in backend/app/api/deps.py. Response schemas and request contracts are in backend/aarogen_openapi.json. Shared patient handlers are mounted under two prefixes for compatibility.

| Method and route | Handler | Direct dependencies | Request model |
|---|---|---|---|
| GET / | backend/app/main.py · root_redirect | Public | — |

## Remaining acceptance work

First deliver database-backed financial operations and patient booking, then validate specimen exceptions, result editing, signed amendments and longitudinal reporting. The user-provided descriptions supplied the reference-screen requirements. The original three images were unavailable for pixel-level comparison. Existing hospital, supplier and printing routes were left intact.
