# Development checkpoint · LAB-002

## ANDROID-002 · 10 December 2026

Baseline audited before source changes. Existing patient SMS challenge and enrollment, password email reset, live bearer session and server role contracts will be reused. The existing phone verification column can be exposed additively. Scope remains disposable and synthetic for testing. [Baseline audit](AAROGEN_ANDROID_002_AUDIT.md)

Implemented native phone verification and both recovery flows. Added sanitized OTP status and resend metadata, additive profile verification, authorization and session handling changes, plus the disposable provider capture and Android integration tests. No migration. Verification is running. The branch review passed six tests. Next run `python -u backend-nest/test/run_parity.py --android002`, then repeat with `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554` and build the debug APK. [Implementation](AAROGEN_ANDROID_002_IMPLEMENTATION.md)

Analyzer passed with 20 Flutter tests. Both live Dart HTTP cases passed against disposable PostgreSQL. LAB-002 passed eight scenarios, branch review passed six, and the Vite rerun passed all 63. The emulator suite and remaining backend reruns are active. The next command after verification is `flutter build apk --debug --no-pub` from `apps/android`. [Verification](AAROGEN_ANDROID_002_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_002_APK_BUILD.md)

The latest disposable backend phase passed 30 targeted cases, and VAULT-002 passed all 98 after a fresh-cluster retry. AUTH-004 found and isolated a NestJS wire-parity gap, which was corrected in the read-only profile projection and its column allowlist. The full parity retest and emulator builds are running.

AUTH-004 rerun exited 0 with 167 Python passes, 31 skips, one clinical diagnostic pass and 32 Nest parity passes. The API 37 Android rerun passed all four device cases after fixing the synthetic mailbox path. The normal APK build is running. Next validate its APK signature, SHA-256, package metadata, emulator install and launch and equality of the installed file. Preserve the separate ANDROID-001 artifact.

**ANDROID-002 is PARTIAL overall.** Software and emulator acceptance are complete using disposable infrastructure and synthetic SMS and email. Approved live provider configuration and delivery receipt testing remain pending. The normal signed debug APK built, displayed on API 37 and matched the installed SHA-256 `24766c95ff065480e0bfd6174098f18c8ab79b1c7765e6242dee3688833f020b`. The ANDROID-001 artifact hash was preserved. No migration was added. For a repeat run, set `PG_BINDIR` to the PostgreSQL 18 binary directory, set `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554` and execute `python -u backend-nest/test/run_parity.py --android002` from the repository root. ANDROID-003 is the next development milestone. [APK](AAROGEN_ANDROID_002_APK_BUILD.md) · [Remaining work](AAROGEN_ANDROID_002_REMAINING_WORK.md)

## ANDROID-001 · 10 December 2026

Repository audit and native scaffold are complete. `apps/android/` contains the Flutter shell, approved logo and launcher assets, Android network policies, session and API services, role selection and the first patient dashboard. Backend routes and both web frontends were preserved. The SDK resolved `http`, `flutter_secure_storage`, `url_launcher` and Flutter localization and test libraries.

Flutter 3.50.2, Dart 3.14.2, Java 25 and the API 37 emulator were verified. The emulator booted as `emulator-5554`. The first debug build stopped at the Gradle distribution fetch. Recovery used the verified Gradle distribution and the completed user-local Android SDK.

**ANDROID-001 is VERIFIED.** Static analysis is clean. The local suite passed 13 tests and skipped the opt-in live case. The `--android001` runner passed the live native bearer case and all three Android device cases on `emulator-5554` against temporary PostgreSQL at revision `0024_lab002_access_enforcement`. The LAB-002 regression rerun passed eight tests. The normal debug APK built, passed SHA-256 and signature verification, and displayed on the API 37 emulator. The app build is preserved at `apps/android/build/verified/AAROGEN-ANDROID-001-debug.apk`. ANDROID-002 is the next milestone for full authentication and backend integration. [Test evidence](AAROGEN_ANDROID_001_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_001_APK_BUILD.md)

## LAB-002-FINAL-CLOSURE · 10 December 2026

Software verdict is **Verified with limitations**. Migration `0024_lab002_access_enforcement` passed the disposable upgrade, downgrade and re-upgrade rehearsal. The runner also preserved a populated 0023 snapshot and analyzer binding. Eight LAB-002 scenarios passed, including Chromium signed release and patient and doctor decryption, policy activation concurrent with competing releases, home custody and collector RLS. [Closure test report](AAROGEN_LAB_002_FINAL_TEST_REPORT.md)

AUTH-004 Python 162 passed and 31 skipped, clinical diagnostic 1 passed, Nest parity 32 passed, branch review 6 passed, VAULT-002 98 passed and Vite 63 passed. Vite compile, lint and build and Next.js compile and lint passed. Reproduce the laboratory run from `backend-nest` with `PG_BINDIR` set to `D:\Program Files\PostgreSQL\18\bin` and `python -u test/run_parity.py --lab002`.

Independent review is next. Slot utilization remains disabled pending reliable historical capacity data. Clinical amendments, production SOP approval and operational validation remain pending. [Closure](AAROGEN_LAB_002_FINAL_CLOSURE.md)

## LAB-002-FINAL · isolated verification, 10 December 2026

The six-scenario LAB-002 suite passed on a disposable PostgreSQL cluster at migration 0022. It checked named technician processing, independently approved TEST ONLY QC, on-site pathologist verification, deterministic PDF generation, patient decryption and competing releases (one winner). The home visit scenario tracked collection through handoff and laboratory receipt. Chromium covered patient, reception and doctor ordering. AUTH-004 finished with 162 passes and 31 skips, its clinical alert check passed, branch review passed six tests, and VAULT-002 passed 98. The remaining browser verification is the assigned bench and on-site signing flow through patient decryption. See the final E2E report for subsequent runs.

## Earlier LAB-002-FINAL checkpoint

Added scoped bench receipt, rejection and result entry using an accepted PROCESS handoff. Added QC policy migration 0022 from verified head 0021, named grants, analyzer binding, versioned rules, evidence and clinical release endpoints. Real clinical SOP values have not been supplied. All configuration must be explicit. The disposable synthetic policy tests and end-to-end release are the next verification steps. Files in backend/app/booking, backend/app/api/v1/qc.py and diagnostics.py, backend/tests/lab002_acceptance.py, lab002_browser.py and frontend/e2e/lab002-browser.mjs contain the changes.

## LAB-002 · 10 December 2026

The latest checkpoint is the real Chromium acceptance run through collection, invoice and payment. The booking migration passed upgrade/downgrade/upgrade. Resume at the named clinical work handoff and verify that only the case-authorized pathologist can release the PDF to the patient's history. Reproduce with python -u test/run_parity.py --lab002 from backend-nest. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

## Directory, slots and intake

Added isolated revision 0021, booking contracts, scheduling service, API, patient appointment form and disposable acceptance runner. The API writes orders through the shared FastAPI function with caller-owned commit and booking price snapshots. The first PostgreSQL rehearsal identified a privilege failure defining a function-level custom setting. The migration now saves and restores the transaction setting explicitly. Next check is the disposable upgrade/downgrade/upgrade and API suite.

## Takeover

Verified the 0020 Alembic head, reviewed the existing portal, billing, identity and branch governance paths and ran the branch, Next.js and Prisma baseline checks. See AAROGEN_CODEX_TAKEOVER_AUDIT.md. No migration at this point. Next task was isolated directory, branch scheduling and appointment persistence. PostgreSQL executable directory is D:\Program Files\PostgreSQL\18\bin. Use backend-nest/test/run_parity.py with disposable databases.

## ANDROID-003 · Contract audit · 11 December 2026

Native account and role selection carry forward from ANDROID-002. FastAPI exposes patient card, history, orders, profiles and consent. Booking and its encrypted reports use a distinct LAB-002 sandbox application. Native patient implementation is in progress. Production remains gated.

## ANDROID-003 · Implementation and local tests · 11 December 2026

The native patient workspace now has a real Health Card QR, LAB-002 booking screens, medical records, profile, consent and access history. Added a scoped PHR document list and preview, browser-compatible encrypted key backups and native PDF rendering. The 25 local Flutter tests pass, including report bytes generated by the existing Python cryptographic helpers and tamper rejection. The baseline LAB-002 suite passed all eight scenarios. Running the live Android interoperability scenario and the existing regression suites before APK verification.

## ANDROID-003 · Sandbox and emulator acceptance · 11 December 2026

The final disposable LAB-002 suite passed all eight scenarios, including emulator-5554 booking changes, exact retry, browser backup import, actual report decryption, native PDF display, cleanup, vault lock and sign-out. Flutter formatting and analysis are clean. Twenty-six Flutter tests passed and the two opt-in native HTTP account tests passed through ANDROID-002. AUTH-004 passed 167 Python tests, its independent clinical diagnostic and 32 Nest parity tests. Branch review passed six, VAULT-002 passed 98, Vite passed 63 and Next.js TypeScript passed. No new database migration.

Reproduce the device case with AAROGEN_ANDROID003_EMULATOR=emulator-5554 and python -u backend-nest/test/run_parity.py --lab002. The signed versioned artifact is being rebuilt with fixed loopback debug endpoints after removing the temporary test configuration. Main API consent, device PHR upload/download, first native key enrollment and QR scanner round-trip are still open. See [implementation report](AAROGEN_ANDROID_003_IMPLEMENTATION_REPORT.md), [test report](AAROGEN_ANDROID_003_TEST_REPORT.md) and [APK build](AAROGEN_ANDROID_003_APK_BUILD.md).

## ANDROID-003 · Signed debug APK verified · 11 December 2026

The normal build at apps/android/build/verified/AAROGEN-ANDROID-003-debug.apk is 194,789,162 bytes, package com.aarogen.health, version 0.3.0+3, Android Debug v2 signed. SHA-256 ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2 matched the installed base APK on emulator-5554. Android displayed the cold launch after 27.161 seconds. Both prior APK checksums matched. The debug artifact uses the loopback service ports documented in the APK record.

Software verdict PARTIAL. Finish device PHR upload/download, live main-app consent actions, native first key enrollment and export, and the QR scanner round-trip before marking ANDROID-003 sandbox verified. Physical-device acceptance, live providers, production infrastructure, independent security and clinical approvals remain open. No Android-004 or Android-005 work started.

## ANDROID-003-FIX · closure in progress · 11 December 2026

PHR request and download handling, consent refresh, first key enrollment recovery, encrypted export cleanup, staff scanner and explicit environment validation are implemented. Exact source and API contracts are recorded in AAROGEN-ANDROID-003-FIX-AUDIT.md. No schema migration. The x86-64 debug preflight compiled Mobile Scanner 7.5.0. Branch review passed six tests and Flutter passed 29 local tests. The first native fixture strategy exceeded the Windows command-line limit. Its replacement sends synthetic inputs through the debug app’s private mailbox over ADB. Main FastAPI and PHR device closure, existing regressions, final release of the debug artifact and checksum verification are in progress.

The seven ANDROID-003-FIX deliverables are present. The universal debug APK installed and launched on API 37 with the published checksum. Separate device runs covered PHR, consent, enrollment, encrypted backups, QR resolution and signed reports. The Vite suite passed 63 of 63. The combined confirmation compiled the integration APK but the API 37 installer exceeded the host deadline. Earlier checkpoint verdict: **PARTIAL**. Physical-device testing is **NOT EXECUTED**. [Acceptance evidence](AAROGEN-ANDROID-003-FIX-TEST-REPORT.md) · [APK verification](AAROGEN-ANDROID-003-FIX-SHA256.md)

## Project Synchronization & ANDROID-004 Readiness · 12 December 2026

Reconciled `ANDROID-003-FIX` (`com.aarogen.health`, `0.3.1+4`) status to **VERIFIED WITH LIMITATIONS** (Software, Disposable Backend, and Emulator Acceptance: API 30 full closure suite passed `316.59s`, API 37 `LAB-002` passed `8/8`, universal APK `cce656cc7c4ba0d85b85f05c9995af5a9ace6c7b6b0d341017d7646fda1b9a6e` verified with `apksigner` and `Get-FileHash`; physical-device testing remains **NOT EXECUTED**). Added reproducible clean source-export script (`scripts/export_clean_source.py`, `3001` entries, `12.31 MB`, `testzip()` PASS), synchronized `AAROGEN_COMPLETE_REMAINING_WORK_MATRIX.md`, audited production integration gaps (sandbox routers unmounted, `docker-compose.yml` PostgreSQL 16 vs 18.4 skew, Next.js vs Vite selection, mock notifications), and prepared `ANDROID-004` Doctor App readiness (`AAROGEN_ANDROID_004_READINESS.md`). Next implementation task: **ANDROID-004 (Native Doctor App in `apps/android/lib/features/doctor/`)**. [Current status](AAROGEN_PROJECT_CURRENT_STATUS.md) · [Closure](AAROGEN_ANDROID_003_FIX_CLOSURE.md) · [Remaining work matrix](AAROGEN_COMPLETE_REMAINING_WORK_MATRIX.md) · [ANDROID-004 readiness](AAROGEN_ANDROID_004_READINESS.md)
