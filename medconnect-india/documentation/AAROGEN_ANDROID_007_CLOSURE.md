# AAROGEN ANDROID-007 | Closure

13 December 2026. **PARTIAL overall. Production BLOCKED.** Test-only software evidence is separated from the remaining hardware, delivery, release and independent review requirements.

| Area | Verdict |
|---|---|
| Software implementation | PARTIAL |
| Performance optimization | PARTIAL |
| Mobile security verification | PARTIAL |
| Android emulator acceptance | PARTIAL |
| Physical-device acceptance | NOT EXECUTED |
| Non-production release-build acceptance | PARTIAL |
| External provider acceptance | BLOCKED |
| Production readiness | BLOCKED |

## A–I. Baseline, performance and background

A–B. Existing Flutter, FastAPI, PostgreSQL and both web clients were preserved. The 13 older APKs included build 0.8.0+9. See AUDIT and PERFORMANCE_BASELINE for the original hash and AVD setup.

C–F. Three baseline and six optimized debug launches with identical AVD and loopback settings. The initial display and the time until UIAutomator saw the enabled action are different observations.

| Metric | 006 | 007 | Change | Relative |
|---|---:|---:|---:|---:|
| Cold initial display ms | 5830 | 5321 | -509 | -8.7% |
| Warm recreation ms | 4108 | 6487 | 2379 | 57.9% |
| Enabled Sign in upper bound ms | 8219 | 18902.5 | 10683.5 | 130.0% |
| Highest sampled PSS KiB | 367064 | 489296 | 122232 | 33.3% |
| Universal debug APK bytes | 214216197 | 176328465 | -37887732 | -17.7% |

Reuse parsed configuration, check foreground authorization once, protect the route while it is pending, limit logo decodes and remove optional Vulkan validation from the compact debug APK. All three ABIs remain. PDF pages use a memory descriptor on API 30+ with lifecycle invalidation. Three MainActivity focus ANRs in the two initial 007 measurement windows block stability acceptance. The cold median excludes three missing observations. Warm startup, interactive delay and peak PSS regressed in these samples. The instrumented and installed clinical tests passed separately. A separate fresh AVD session had no ANR in three runs and medians of 3464 ms cold and 3206 ms warm. Its sampled PSS still peaked 19.2% above baseline. The earlier timeouts remain open. Review PERFORMANCE_COMPARISON for complete samples and limitations. Limited PSS measurements cannot establish long-run memory behavior.

G–I. Bounded concurrent dashboard reads, selective doctor requests and a single in-flight badge read reduce avoidable work. Under active RLS the 512-row notification benchmark fell from 21.638 to 3.288 ms median over five pairs. No credential or consent cache. No new location, polling or background service. Battery life, physical-device frame times and end-to-end download size are open.

## J–O. Mobile security

J–M. Auth, branch restrictions, consent, encrypted report handling and session regression passed on test data. Primary and backup TLS sockets, wrong and expired certificates, mismatch, interruption and cleartext denial were exercised locally. Signer gate and local lockout are covered in Dart. Live Play attestation, real biometrics and approved certificate rollout remain blocked or untested.

N–O. Test card and sample parsers, branch denial and emulator prompt denial passed. The exact packaged APK passed the emulator login, MFA, branch, inbox, settings, camera control and sign-out test. The two camera permission cycles produced two connects and two disconnects. There was no active client after exit. No optical scan claim. The APK content scan, v2 signature and Dart inventory ran locally. Automatic approval review rejected external npm audit and temporary Bandit/pip-audit installation over external dependency metadata. Hosted and independent testing remain outstanding.

## P–V. Workflows and tests

P–R. Automated native screens reached Patient, Doctor, Laboratory Owner, Branch Admin, Receptionist, Phlebotomist, Technician and Pathologist. UI_ACCEPTANCE distinguishes UI actions and repository transactions. An authorized workstation signed V1 and V2. The original remained intact. Both apps verified the amendment. Revocation and withdrawal protections passed in their respective tests. Notification isolation, leases, preferences, cancellation, read-back and stale access were checked. No live delivery.

S–V. No new migration. Head 0028_android_006. Flutter analyzer clean, 79 pass and two live skips executed separately. AUTH 177 with 32 historical skips, VAULT 98, LAB 10, CLINICAL-004 1, CLINICAL-005 3, notifications 9, Nest 32 and Vite 66. Full matrix in TEST_REPORT. API 30 emulator only. PHYSICAL_DEVICE_TEST_PLAN records the missing device evidence.

## W–Z. Artifacts and decision

W. apps/android/build/verified/AAROGEN-ANDROID-007-debug.apk, com.aarogen.health 0.9.0+10, 176328465 bytes. Android Debug certificate, v2. SHA-256 `2C89B0C7A7EA56837B150BA4A9528BB874624E97D011976536AB9AE19BA24657`. Reproduction in APK_BUILD. The source export is apps/android/build/verified/AAROGEN-ANDROID-007-source.zip. Hashes are adjacent .sha256 files.

X–Y. Packaging passed with test signing and no configured services. The ARM64 test APK is 27057811 bytes and the test AAB is 64033798 bytes. RELEASE_BUILD contains exact paths and hashes. Configured release runtime acceptance is BLOCKED. No store publication, production signing, commercial operation, clinical activation or real provider traffic. REMAINING_WORK lists the unresolved acceptance gates including approved clinical policy and governance.

Z. Recommend **DESKTOP-001** as the next major platform implementation milestone. Work stops at ANDROID-007.

## Reproduction notes

Use medconnect-india as working directory and configure the local toolchain documented in APK_BUILD. Generated .dart_tool and build directories and test diagnostics are excluded from the source export. Every role result used synthetic identities. No new production dependencies, database migration, credentials or clinical decision thresholds. Do not reuse the TEST ONLY signing, emulator HTTP origins, sample data or clinical fixtures outside the isolated environment.

Relevant changed files include

- apps/android/pubspec.yaml
- apps/android/android/app/build.gradle.kts
- apps/android/lib/main.dart
- apps/android/lib/app/integrity_policy.dart
- apps/android/lib/app/app.dart
- apps/android/lib/features/auth/auth_screen.dart
- apps/android/lib/features/patient/patient_dashboard.dart
- apps/android/lib/app/app_guard.dart
- apps/android/lib/features/doctor/doctor_workspace.dart
- apps/android/lib/features/lab/lab_workspace.dart
- apps/android/lib/features/mobile/mobile_repository.dart
- apps/android/lib/features/mobile/notice_center.dart
- apps/android/test/android007_test.dart
- apps/android/lib/features/patient/private_pdf.dart
- apps/android/lib/app/mobile_strings.dart
- apps/android/android/app/src/main/kotlin/com/aarogen/health/MainActivity.kt
- scripts/export_clean_source.py
- scripts/test_export_clean_source.py
- backend/tests/android004_apk.py
- backend/app/booking/mobile.py
- backend/tests/android006_acceptance.py
- backend/tests/lab002_browser.py
- apps/android/integration_test/lab005_live.dart
- apps/android/integration_test/doctor004_test.dart
- backend/app/core/config.py
- frontend/e2e/lab002-browser.mjs
- scripts/android007_apk_review.py
- scripts/android007_measure.py
- scripts/android007_tls_fixture.py
- apps/android/test/android007_tls_test.dart

- scripts/test_android007_measure.py
- apps/android/android/app/proguard-rules.pro

For the full command matrix, issue history and skip coverage, see AAROGEN_ANDROID_007_TEST_REPORT.md. The dedicated app logs use the a007- prefix in apps/android/.dart_tool. Use the 007 artifact name in apps/android/build/verified rather than an intermediate integration target.
