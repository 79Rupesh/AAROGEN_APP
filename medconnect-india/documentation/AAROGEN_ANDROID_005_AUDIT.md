# ANDROID-005 | Repository audit | 12 December 2026

The existing checkout is medconnect-india on main. It contains local Codex and Antigravity work, including the earlier, uncommitted 0026 migration. No applicable AGENTS.md was found. No git reset, stash, migration rewrite, production connection or release signing was used. The previous versions are retained separately under apps/android/build/verified. Version 0.6.0+7 follows the measured 0.5.0+6 baseline.

## Prior milestone evidence

The development checkpoint, implementation tracker, phase status, remaining work, SECURITY-001-FIX, ANDROID-004 closure, CLINICAL-004 test and remaining work reports, LAB-002 closure, branch, PHR and VAULT records describe separate test environments. Historical counts are excluded from this run.

The previous AAROGEN-CLINICAL-004-debug.apk was 189207454 bytes. Its SHA-256 was e0f0a782226e292a44b251e9cec7d95c653562318c35b69e620a042972ea8144. aapt reported com.aarogen.health, versionName 0.5.0, versionCode 6. apksigner confirmed Android Debug v2. After an offline first attempt, installation on emulator-5556 succeeded. The installed digest matched. Launch reported COLD, TotalTime 8360 ms and WaitTime 8387 ms. The app was foregrounded. Android showed a wait dialog, followed by the Flutter message "App configuration is unavailable." The old binary cannot complete clinical login. No changes were made to those bytes.

- backend/tests/test_clinical_004.py used a nonexistent User.doctor_qualification field. The test now uses the real model fields. The isolated run and reruns are in the test report.
- apps/android/lib/features/doctor/doctor_workspace.dart cleared the selected grant on entering consultations and prescriptions. The fix preserves the current grant and its expiry checks only while using its child pages. The Android signing form requires explicit input for the medicine route and separate review.
- apps/android/lib/features/patient/patient_repository.dart already had methods for consultations, prescription PDFs and appointments. Prior patient screens did not expose these contracts. The new ClinicalRecords view is reached through Medical records.
- frontend-vite/src/pages/doctor/DoctorAppointmentsPage.tsx uses appointment contracts. DoctorClinicalEntryPage.tsx uses append-only clinical entries. Typed endpoint definitions do not demonstrate complete browser draft, finalization or signed prescription authoring. Next.js and Vite remain distinct clients.
- backend/app/api/v1/clinical_004.py wraps documents for storage with a server-controlled key derived for the consent. The server unwraps and returns authorized PDF bytes. This differs from recipient-encrypted laboratory reports. The patient client checks the document against the authenticated server's signing key and record metadata.

## Laboratory baseline

The Android laboratory entry was a role card and camera scanner. The authority for booking, patient reuse, home visits, dispatch, technician actions and report release is backend/app/booking. Branch roles and resource visibility come from backend/app/branch_sandbox, revisions 0020 through 0024 and their live SQL checks. Alembic head is 0026_clinical_004. No ANDROID-005 migration was necessary. The implementation uses the existing application database role and leaves the sandbox factory restricted to testing. No additional clinical writer was added.

See [API and feature inventory](AAROGEN_ANDROID_005_API_MATRIX.md), [security gate](AAROGEN_ANDROID_005_SECURITY_GATE.md) and [acceptance evidence](AAROGEN_ANDROID_005_E2E_REPORT.md).
