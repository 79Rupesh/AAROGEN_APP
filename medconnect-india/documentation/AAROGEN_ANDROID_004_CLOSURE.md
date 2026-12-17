# AAROGEN ANDROID-004 | Implementation and acceptance | 12 December 2026

The scope is the native Flutter Doctor workspace with the existing Patient App, FastAPI and PostgreSQL. All acceptance data, lab policies and credentials were synthetic. This evidence is for development only. Paths below are relative to medconnect-india.

## A to M | Findings and changes

| Item | Evidence and limitations |
| --- | --- |
| A. [Audit](AAROGEN_ANDROID_004_AUDIT.md) | The previous Android version was 0.3.1+4. The Doctor landing card lacked a native workspace. Vite, Next.js, FastAPI and the patient crypto implementation provided contracts to reuse. Existing shared security changes were retained. |
| B. [Prerequisites](AAROGEN_ANDROID_004_SECURITY_GATE.md) | The original factor response did not establish fresh verification on later Doctor requests. The earlier pin check was too late. Session-bound verification, early pinning and isolated 0025 schema coverage were implemented and tested. |
| C. [Architecture](AAROGEN_ANDROID_004_ARCHITECTURE.md) | Preserved FastAPI authority, live session checks, browser CSRF, tenant isolation, patient consent, patient reports and separate testing services. The native client uses Flutter and Dart. All eight older verified APKs remain available. |
| D. [Native features](AAROGEN_ANDROID_004_DOCTOR_DASHBOARD.md) | Added dashboard counts, grant and request lists, patient history, review forms, orders, key handling, secure report viewing, read-only professional profile, session controls, Hindi and English, and in-app consent notifications. |
| E. [Authorization](AAROGEN_ANDROID_004_PATIENT_ACCESS.md) | Protected requests enforce the current role, live account and recent MFA. Clinical permissions require a verified doctor and valid grant. Test denials include patient role, suspended doctor, stale session, missing verification and recovery replay. Health ID starts a consent request. No unrestricted patient search. |
| F. [Consent](AAROGEN_ANDROID_004_CONSENT.md) | Approval belongs to the patient. A report grant alone could not authorize a clinical write. Tested pending, new approval, wrong patient, self-approval, expiry and revocation. Revocation denied subsequent capsule access. |
| G. [Consultations](AAROGEN_ANDROID_004_CLINICAL_WORKFLOWS.md) | The native repository submitted a synthetic entry, retrieved the attributed record and verified patient history visibility. The API rejected replacement and handled concurrent duplicate requests. Notes and manually coded diagnoses use the existing record types. No server-side draft or amendment lifecycle. |
| H. [Prescriptions](AAROGEN_ANDROID_004_PRESCRIPTIONS.md) | PARTIAL for explicitly unsigned manual records. BLOCKED for digitally signed issuance. Prescription authority and signer keys need separate governance. |
| I. [Orders](AAROGEN_ANDROID_004_LAB_ORDERS.md) | Tested branch catalog, indication, persisted order and scoped history, request replay and unauthorized attempts. Branch booking remains a testing service. Missing patient inbox for pending doctor orders. |
| J. [Doctor keys](AAROGEN_ANDROID_004_DOCTOR_KEYSTORE.md) | Verified first enrollment, challenge proof, encrypted export and re-import, second enrollment denial, invalid passphrase and mismatched key rejection. Replacement and recovery with report rewrapping remain separate work. |
| K. Interoperability | The Android Doctor vault opened a Chromium-generated envelope. A patient-authorized browser operation wrapped the document key for the Doctor. Separately, Chromium opened the Android-exported patient backup. |
| L. [Signed PDF](AAROGEN_ANDROID_004_SECURE_REPORTS.md) | The LAB-002 Chromium fixture completed TEST ONLY QC, signing and release. The native integration run checked recipient, order, version, authenticated decryption, Ed25519 and SHA-256 before PDF display. Negative cases and buffer cleanup passed. A separate patient integration run verified viewing. |
| M. [Security](AAROGEN_ANDROID_004_SECURITY.md) | Added session-bound factor checks with a 15-minute freshness window, throttling, audit events, scoped report metadata, grant rechecks, create-only key protection, idempotent requests and strict pre-transmission pin checks. Production security assurance remains open. |

## N to Q | Implementation inventory

These paths describe the milestone changes and their tests. The working tree also contains earlier SECURITY-001-FIX work. This is not a claim of authorship for every uncommitted file.

### N. Backend and browser clients

- `backend/app/api/doctor_access.py`, `backend/app/api/v1/{auth,doctors,clinical_entries}.py` and `backend/app/booking/app.py` implement enforcement, contract extensions and test-service parity.
- `backend/tests/{auth004_setup,android003_fix_acceptance,android004_apk,lab002_acceptance,lab002_browser,session_helpers}.py` and `backend-nest/test/run_parity.py` supply scoped fixtures and acceptance runners.
- Related backend regressions live under `backend/tests/test_{clinical_core,doctor_key_rewrapping,doctor_portal_and_consent,endpoint_coverage_audit,numeric_health_id,portal_handoff}.py`.
- Vite uses `frontend-vite/src/lib/api/client.ts`, `frontend-vite/src/pages/doctor/{DoctorPortal,DoctorVerification}.tsx` and `frontend-vite/src/test/{web003DoctorPortal,web003FixPatientLookup,web003VerifySecurity}.test.tsx`.
- Next.js uses `frontend/src/app/dashboard/doctor/layout.tsx`, `frontend/src/lib/api.ts`, `frontend/src/features/doctor/components/DoctorVerification.tsx` and `frontend/e2e/lab002-browser.mjs`.

### O. Android files under apps/android

- `lib/main.dart`, `lib/app/{app,strings,doctor_strings,integrity_policy,pinned_http_client}.dart`, `lib/core/api_client.dart`.
- `lib/features/doctor/{access_panels,clinical_panels,doctor_repository,doctor_vault,doctor_workspace}.dart` and shared `lib/features/patient/{report_crypto,private_pdf}.dart`.
- `pubspec.yaml` and `android/app/src/debug/AndroidManifest.xml`. The emulator rendering adjustment is debug-only.
- `test/{doctor004_test,security_001_fix_pinning_test,security_001_integrity_test}.dart` and `integration_test/{doctor004_test,lab002_fixture,patient003_test,patient003_fix_test}.dart`.

### P. Database

ANDROID-004 adds no migration. The isolated migration rehearsal applies existing `backend/alembic/versions/0025_security_001_mfa.py`. The VAULT historical fixture loads that factor schema before the comparison snapshot. Production schema, RLS and clinical configuration were not changed by this rehearsal.

### Q. [API contract matrix](AAROGEN_ANDROID_004_API_MATRIX.md)

Added GET `/api/v1/auth/mfa/status` and GET `/api/v1/doctors/consents/{consent_id}/orders`. Extended existing grant filters, history pagination, report signature metadata, create-only enrollment and operation IDs. The matrix lists reused session, MFA, consent, key, catalog, clinical, report and booking methods, response fields and permission boundaries.

## R to Z | Evidence and decision

- **R. [Flutter checks](AAROGEN_ANDROID_004_TEST_REPORT.md)** passed static analysis and 44 tests. The two live-only cases skipped in this invocation passed in the dedicated runner.
- **S. Regression checks** passed AUTH-004 (177 with 31 schema-specific skips), a clinical diagnostic (1), NestJS (32), VAULT-002 (98), branch review (6), ANDROID-002 (30 Python and 2 Flutter), LAB-002 (9), patient report (1 selected) and patient restart (1 host case). Vite passed 63 tests across 15 files. Next.js typecheck and lint exited 0. Counts include overlapping scenarios. See the test report for flags, initial failures and reruns.
- **T. [Emulator acceptance](AAROGEN_ANDROID_004_E2E_REPORT.md)** passed the integration scenarios and a separate checksum-matched APK login, MFA, dashboard, patient list and sign-out check on emulator-5556 API 30. The clinical and cryptographic tests used the native integration entrypoints with real isolated services. They were not repeated as end-to-end taps on the packaged app.
- **U. Physical-device acceptance** was NOT EXECUTED. No authorized physical device was used. Hardware-backed storage, biometric policy, camera, accessibility, process lifecycle and real device performance still require verification.
- **V. [APK](AAROGEN_ANDROID_004_APK_BUILD.md)** is `apps/android/build/verified/AAROGEN-ANDROID-004-debug.apk`, com.aarogen.health, 0.4.0+5, 213,698,802 bytes. SHA-256 `ec08c04cad6624e7b911deac48622d99ed18a0ac1006f565134a93982e7e35ce` matched the installed file before and after testing. Android Debug v2 signature passed. The three cold starts exceeded the Android wait timeout. Display times were 27.354, 20.598 and 31.206 seconds. Investigate debug startup and benchmark on real hardware before device acceptance.
- **W. Documentation** includes the 17 requested reports linked here, the development checkpoint, implementation tracker, phase status and open work list.
- **X. [Remaining work](AAROGEN_ANDROID_004_REMAINING_WORK.md)** includes MISSING consultation drafts, versioned amendments, Doctor scheduling and diagnosis catalog. Signed prescriptions, unrestricted Doctor QR resolution and access to PHR through a laboratory grant are BLOCKED. Notifications are PARTIAL with authenticated in-app events. Live delivery, independent security assessment, production MFA, managed limiting, approved pins, attestation, KMS, private storage, malware scanning, restore tests, approved clinical SOPs and governance remain outstanding.
- **Y. Production release** is BLOCKED. No production keys, signed prescriptions, release signing, clinical activation or external publication were performed. This development APK depends on local test services.
- **Z. Next milestone** is CLINICAL-004. Begin by agreeing server-owned consultation draft, revision, finalization and amendment contracts and clinician signing governance with authorized reviewers. No work on that separate milestone was started.

## Verdicts

| Area | Verdict | Boundary |
| --- | --- | --- |
| Software implementation | VERIFIED WITH LIMITATIONS | Supported native Doctor contracts and patient regressions passed. Advanced clinical features remain open. |
| Security verification | VERIFIED WITH LIMITATIONS | Isolated enforcement, cryptographic and denial checks passed. Independent review and production controls are outstanding. |
| Emulator acceptance | VERIFIED WITH LIMITATIONS | Integration suite and installed login workflow passed. Debug startup was slow. |
| Physical-device acceptance | NOT EXECUTED | No authorized hardware run. |
| Production release | BLOCKED | Clinical, regulatory, operational and security prerequisites are unresolved. |
