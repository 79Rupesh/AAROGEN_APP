# AAROGEN ANDROID-003 implementation report

11 December 2026

**ANDROID-003 SOFTWARE · PARTIAL.** Signed-report cryptography, viewer cleanup and sandbox booking passed native acceptance. Consent and vault flows still need their own device coverage.

**PRODUCTION RELEASE · BLOCKED.** Provider, infrastructure, independent security and clinical approvals remain open.

## Audit and preservation

Existing Flutter authentication, rotating bearer sessions, registration, verification and recovery were carried forward. The platform keeps FastAPI as the clinical writer. Main, LAB-002 and PHR contracts have distinct origins. The versioned ANDROID-001 and ANDROID-002 APKs remain in `apps/android/build/verified/`. See [repository audit](AAROGEN_ANDROID_003_AUDIT.md) and [patient architecture](AAROGEN_ANDROID_003_PATIENT_ARCHITECTURE.md).

## File and dependency changes

- New application files under `apps/android/lib/features/patient/` are `booking_repository.dart`, `booking_screen.dart`, `documents_screen.dart`, `medical_records.dart`, `patient_consent.dart`, `patient_profile.dart`, `patient_vault.dart`, `patient_widgets.dart`, `private_pdf.dart` and `report_crypto.dart`. The patient dashboard and repository were extended. `lib/app/patient_strings.dart` adds Hindi labels.
- Updated app plumbing includes `lib/app/app.dart`, `configuration.dart`, `strings.dart`, `lib/core/api_client.dart`, `lib/features/auth/auth_contracts.dart`, `session_controller.dart` and native `MainActivity.kt`.
- `apps/android/pubspec.yaml` and `pubspec.lock` add `cryptography` 2.9.0, `qr_flutter` 4.1.0 and transitive `qr` 3.0.3. PDF rendering and selection use platform APIs.
- Updated FastAPI files are `backend/app/api/v1/patients.py`, `backend/app/schemas/patient.py` and `backend/app/phr/documents.py`. The additions are conditional first public-key enrollment, report version and signer status metadata and an owner-only PHR document list. Existing clinical writers and database migrations carry forward.
- Added TEST ONLY native contract, Python crypto fixture and device acceptance tests. `backend/tests/lab002_browser.py` and `frontend/e2e/lab002-browser.mjs` can pass an encrypted browser backup and report identity to the emulator on explicit opt-in. PHR metadata authorization checks extend `backend/tests/test_vault_002_api.py`.

## Features and evidence

| Feature | Status | Evidence |
| --- | --- | --- |
| Patient dashboard, profile and native navigation | IMPLEMENTED BUT NOT FULLY VERIFIED | [Dashboard](AAROGEN_ANDROID_003_PATIENT_DASHBOARD.md) |
| Permanent Health ID and QR | IMPLEMENTED BUT NOT FULLY VERIFIED | [Health Card](AAROGEN_ANDROID_003_HEALTH_CARD.md) |
| Discovery, branch catalog, booking, history, cancellation | SANDBOX ONLY | [Laboratory booking](AAROGEN_ANDROID_003_LAB_BOOKING.md) |
| Home collection and sample tracking | SANDBOX ONLY | [Home collection](AAROGEN_ANDROID_003_HOME_COLLECTION.md) |
| Prescriptions, encounters and report history | IMPLEMENTED BUT NOT FULLY VERIFIED | [Medical records](AAROGEN_ANDROID_003_MEDICAL_RECORDS.md) |
| Signed LAB-002 report authentication and decryption | IMPLEMENTED AND VERIFIED | [Native cryptography](AAROGEN_ANDROID_003_NATIVE_CRYPTO.md), [E2E report](AAROGEN_ANDROID_003_E2E_REPORT.md) |
| Native PDF viewer and cleanup | IMPLEMENTED AND VERIFIED | [Secure PDF viewer](AAROGEN_ANDROID_003_SECURE_PDF_VIEWER.md) |
| Patient keystore creation, backup interoperability and export | IMPLEMENTED BUT NOT FULLY VERIFIED | Browser import, locked-state enforcement and wrong-passphrase rejection passed in the emulator. Native first enrollment and export remain pending on-device. [Patient keystore](AAROGEN_ANDROID_003_PATIENT_KEYSTORE.md) |
| Consent approval, rejection, revocation and audit feed | IMPLEMENTED BUT NOT FULLY VERIFIED | [Consent](AAROGEN_ANDROID_003_CONSENT.md) |
| Document vault | SANDBOX ONLY | [Medical records](AAROGEN_ANDROID_003_MEDICAL_RECORDS.md), [Security](AAROGEN_ANDROID_003_SECURITY.md) |
| Provider-backed notifications and live account delivery | BLOCKED BY EXTERNAL PROVIDER | [Remaining work](AAROGEN_ANDROID_003_REMAINING_WORK.md) |
| Clinical production activation and production signing | BLOCKED BY CLINICAL APPROVAL | [Remaining work](AAROGEN_ANDROID_003_REMAINING_WORK.md) |

See the [API matrix](AAROGEN_ANDROID_003_API_MATRIX.md), [test results](AAROGEN_ANDROID_003_TEST_REPORT.md), [APK evidence](AAROGEN_ANDROID_003_APK_BUILD.md) and [development checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md) for reproduction and verification. ANDROID-004 and ANDROID-005 remain separate milestones.

## Verified artifact and remaining acceptance

Flutter analysis passed with no issues and all 26 local tests passed. The isolated account rerun passed 30 backend and two live Flutter HTTP checks. LAB-002 passed all eight scenarios including the final emulator case. AUTH-004 passed 167 Python checks, the separate clinical diagnostic and 32 Nest parity checks. Branch review passed six, VAULT-002 passed 98, Vite passed 63 and Next.js TypeScript passed.

The 194,789,162-byte debug APK for `com.aarogen.health` version `0.3.0+3` is at `apps/android/build/verified/AAROGEN-ANDROID-003-debug.apk`. Its SHA-256 `ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2` matched after installation on emulator-5554. The foreground activity displayed after a 27.161-second cold launch. The existing Android 001 and 002 checksums matched. Physical-device verification, independent security review, live provider verification and clinical approval remain open. [APK build record](AAROGEN_ANDROID_003_APK_BUILD.md)

