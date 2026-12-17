# ANDROID-005 | Application architecture

The existing Material application keeps its AAROGEN theme, logo, package, locale controller and account session. The native code is under apps/android/lib. No additional mobile framework is used.

| Component | Responsibility |
| --- | --- |
| app/app.dart, features/auth/auth_contracts.dart and session_controller.dart | Select only server-returned active memberships. Unknown staff roles have no workspace. A change of workspace retires the old request scope. |
| features/lab/lab_repository.dart | Validate membership, lab ID, session epoch, environment and selected branch. Separate the trusted auth origin from the configured LAB-002 origin. Unknown fields or grants cannot grant an additional role. |
| features/lab/lab_workspace.dart | Factor setup or verification, branch selection, loading and error states, confirmation, locale and session controls. A branch grant check runs every 20 seconds and before submission. Expiry, lifecycle pause, account changes and disposal clear protected state. The server checks every operation independently. |
| features/lab/operations.dart | Owner, branch administrator, appointment desk, server quote, check-in and recorded payment forms. |
| features/lab/clinical_work.dart | Assigned home visits, sample receipt, result capture, technical review, QC evidence and restricted professional worklist. |
| features/lab/health_card_scanner.dart | Explicit camera activation, single-payload validation and separate handling of sample identifiers. |
| app/lab_strings.dart | Additional English source labels and Hindi translations. Identifiers and clinical text are unchanged. |
| features/patient/clinical_records.dart | Patient-visible consultations, signed prescription checks, private PDF rendering and availability for previously seen clinicians. |
| backend/app/booking/staff.py | Testing-only projection of branch and role metadata, approved operations, QR resolution and named review tasks. Reuses existing branch handlers. |
| frontend-vite/src/pages/lab/LabPortal.tsx | Reuses the existing factor component for LAB-002 browser users. |

No local role elevation, offline patient cache or automatic replay of a failed write is used. Protected screens use the shared API client, including the existing refresh logic. The new debug environment requires explicit loopback service origins.
