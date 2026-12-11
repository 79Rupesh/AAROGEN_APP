# AAROGEN ANDROID-003-FIX acceptance report

## Software and production status

**ANDROID-003-FIX software — VERIFIED WITH LIMITATIONS.** All seven requested deliverables exist. The complete native closure suite passed on an Android 11 API 30 emulator against real main FastAPI and PHR services on disposable PostgreSQL. Two Flutter device cases and the enclosing pytest passed, including Chromium backup interoperability and process restart. The separate API 37 LAB-002 run verified booking through signed-report access. The signed universal APK installed and launched on API 37 with the published SHA-256. Physical-device testing is **NOT EXECUTED**. Production activation remains **BLOCKED** pending provider, infrastructure, security, clinical and operational approvals.

## Implemented changes

- PHR uploads are prepared with an owner-scoped retry identity and format and size checks. The app validates the server receipt, downloads through the authenticated grant flow, and clears owned document buffers on exit. The Android system picker selection is bound to the current login.
- The consent screen refreshes server data on return and after mutation. The repository checks the requested scope before opting into clinical access. Provider-side access still depends on the main FastAPI grant.
- First enrollment recovers a committed public key only if it matches the protected local draft. Exports use the existing browser envelope. Invalid imports leave the registered key and stored backup intact.
- The Android staff workspace has a QR camera surface. The scanner validates the known envelope and asks the authorized main resolver to check the checksum and registry. The static card format contains no signature, expiration or one-use token. Registry status is checked before displaying a result.
- Build environments have explicit origins. Debug HTTP is loopback-only. The main API access logger records the route template in place of raw identifiers. Database audit events and schema are preserved.

## Changed paths

| Area | Files |
| --- | --- |
| Flutter configuration and entry UI | `apps/android/lib/app/configuration.dart`, `apps/android/lib/app/app.dart`, `apps/android/pubspec.yaml`, `apps/android/pubspec.lock` |
| Patient and staff features | `apps/android/lib/features/auth/session_controller.dart`, `apps/android/lib/features/patient/document_repository.dart`, `apps/android/lib/features/patient/documents_screen.dart`, `apps/android/lib/features/patient/patient_consent.dart`, `apps/android/lib/features/patient/patient_repository.dart`, `apps/android/lib/features/patient/patient_vault.dart`, `apps/android/lib/features/lab/health_card_scanner.dart` |
| Android platform | `apps/android/android/app/src/main/AndroidManifest.xml`, `apps/android/android/app/src/main/kotlin/com/aarogen/health/MainActivity.kt` |
| Server and tests | `backend/app/main.py`, `backend/tests/test_logging.py`, `backend/tests/android003_fix_acceptance.py`, `backend/tests/lab002_browser.py`, `backend-nest/test/run_parity.py`, `frontend/e2e/android003-fix-browser.mjs` |
| Web privacy hardening | `frontend/public/sw.js`, `frontend/e2e/offline-cache-privacy.spec.ts`, `infrastructure/docker/nginx/nginx.conf` |
| Flutter fixtures and tests | `apps/android/test/support.dart`, `apps/android/test/patient003_fix_contract_test.dart`, `apps/android/integration_test/patient003_fix_test.dart`, `apps/android/integration_test/patient003_test.dart` |
| Milestone records | `documentation/AAROGEN-ANDROID-003-FIX-AUDIT.md`, `documentation/AAROGEN-ANDROID-003-FIX-TEST-REPORT.md`, `documentation/AAROGEN-ANDROID-ENVIRONMENT-CONFIG.md`, `documentation/AAROGEN-ANDROID-CRYPTO-BACKUP-COMPATIBILITY.md`, `documentation/AAROGEN-ANDROID-003-FIX-BUILD-SIZE.md`, `documentation/AAROGEN-ANDROID-003-FIX-SHA256.md`, `documentation/AAROGEN_DEVELOPMENT_CHECKPOINT.md` |
| Debug artifacts | `apps/android/build/verified/AAROGEN-ANDROID-003-FIX-debug.apk` and the three standalone ABI variants in the same directory. |

No database migrations. PHR tests use the existing isolated schema and synthetic scanner, object storage and KMS providers.

## Verification record

Run the Flutter commands from `apps/android` and the Python commands from repository root.

| Command | Outcome |
| --- | --- |
| `flutter pub get` | Passed. Pinned Mobile Scanner 7.5.0. |
| `dart format --output=none --set-exit-if-changed lib test integration_test` | Passed. |
| `flutter analyze --no-pub` | Passed with no issues. |
| `flutter test --no-pub --reporter expanded` | 29 passed, 2 opt-in live tests skipped locally. |
| `AAROGEN_ANDROID003_FIX_SCOPE=all` and `AAROGEN_ANDROID003_FIX_EMULATOR=emulator-5556` with `python -u backend-nest/test/run_parity.py --android003-fix` | API 30, two Flutter cases passed and the enclosing pytest passed in 316.59 seconds. Both device completion markers and denial of the real Android camera permission prompt were required. The process exited 0. Evidence is `apps/android/.dart_tool/android003-fix-android11-closure.log`. |
| `python -u backend-nest/test/run_parity.py --branch-review` | 6 passed. |
| `python -u backend-nest/test/run_parity.py --auth004` | 168 passed, 31 skipped, one separate clinical diagnostic passed, and 32 Nest parity tests passed on the serial rerun. |
| `python -u backend-nest/test/run_parity.py --lab002` | 8 passed, including Chromium booking through signed-report release. |
| `AAROGEN_ANDROID003_EMULATOR=emulator-5554` with `python -u backend-nest/test/run_parity.py --lab002` | 8 passed on the refreshed isolated database, including Chromium and the Android booking and signed-report replay. The native case passed once and the outer suite exited 0. |
| `python -m pytest tests/test_logging.py -q` from `backend` | 7 passed, including FastAPI route redaction and a regression check over the Nginx access-log configuration. |
| `npx --no-install playwright test e2e/offline-cache-privacy.spec.ts --workers=1` from `frontend` | 1 passed in a fresh Chromium session. The service worker cached the approved static chunk, public icon and manifest. Cache inspection confirmed private responses, HTML, redirects, authenticated requests, APIs and requests containing query parameters stayed out. The worker removed its old cache and preserved the unrelated test cache. |
| `python -u backend-nest/test/run_parity.py --vault002` | Final full run passed all 98 tests and matched the public relation and ACL snapshot. An earlier run reached 97 passed and one missing upload response field. The targeted rerun passed all 15 affected cases. |
| `npm test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000` from `frontend-vite` | 63 of 63 passed across all 15 files in 202.24 seconds with the emulator stopped. Earlier full runs under competing workloads recorded 62 and 59 passes. The Android changes preserve the shared HTTP schemas. Evidence is `apps/android/.dart_tool/android003-fix-vite-closure.log`. |
| `npx --no-install tsc --noEmit --incremental false` from `frontend` | Passed. |

## Security coverage and release boundary

The Nginx access-log format now uses an allowlist of operational fields. Identifiers from raw URLs, query strings and referrers are excluded. The proxy regression inspects the checked-in configuration. A deployed Nginx instance, its error logs and upstream logging services still need an operational review. The Chromium test exercises the actual service worker in a browser with synthetic responses. The Android tests use real FastAPI authorization and synthetic accounts. Independent review of the deployed web and mobile configuration is a separate release requirement. [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) · [OWASP MASVS](https://mas.owasp.org/MASVS/)

## Device run history

The closure emulator requires `AAROGEN_ANDROID003_FIX_EMULATOR=emulator-5554` and `python -u backend-nest/test/run_parity.py --android003-fix`. The helper runs main FastAPI and the PHR application on separate private ports backed by disposable PostgreSQL. It uses ADB reverse on ephemeral ports and removes the forwards and fixture files afterward.

The first device attempt hit a Windows command-length limit. Synthetic inputs now enter a private runtime mailbox. The next trial reached the Android file picker and the PHR upload. The test matched the upload form title before it could open the persisted row. The corrected test waits for the expansion row. Subsequent attempts hit ADB timeouts while polling activity state and transferring the synthetic PDF. ADB briefly reported the emulator offline while installing the verified APK. The emulator cold boot completed with 7.6 GB available on its data partition.

After the cold boot, Android passed system PDF selection, authenticated PHR upload and listing, PDF download and rendering, viewer cleanup, duplicate upload idempotency, and cross-patient grant and download denial. The run then stopped on the consent test's mismatched Flutter key type. The test selector now uses the row's actual key type.

The next combined run timed out waiting for the document row to appear. The runner defaults to the full test and supports `AAROGEN_ANDROID003_FIX_SCOPE=remaining` so consent, enrollment, backup, and QR can be established on an independent disposable emulator run.

The independent emulator run verified native login, patient registration, logout, and recovery after expiry of the actual disposable session. It displayed pending consent, denied another patient's approval, confirmed approve, reject and revoke through FastAPI, verified audit history, and checked doctor access before approval and after revocation.

The same native case passed initial public-key registration, recovery after the registration response was dropped, key-replacement denial, encrypted export, same-device import, malformed backup rejection, and browser-to-Android import. The native barcode decoder read the existing web format, and FastAPI enforced authorization, checksum, and card status. The camera permission denial used the Android runtime dialog. The outer test runner encountered HTTP 401 during the follow-up host check because its initial 15-minute access token had expired during the Android build. The runner now uses a fresh authenticated session to retrieve the registered public key before Chromium import.

On the next run, Flutter's default integration-test uninstall removed the app's private files after the passing Android case. The harness now passes `--no-uninstall` and uses ADB shell exit status when retrieving the mailbox. Separate test-name filters allow a real process restart with the same installed app identity and private storage.

The corrected independent run passed both Flutter cases and the outer disposable PostgreSQL test. Chromium imported the Android-generated backup using the registered public key. A real Android process restart then restored the session through FastAPI token refresh, imported the backup, and completed vault lock and logout.

A subsequent combined run again passed PHR, consent, session expiry, enrollment and the in-app backup checks. It timed out on the Android repeat-denial prompt, which uses a different deny control after a prior denial. The runner now recognizes both Android deny controls and requires explicit completion markers from both Flutter cases before it records a pass.

The existing LAB-002 Android replay also uses a private runtime mailbox. Its Chromium-produced login and backup fixtures stay outside Flutter build configuration. The fresh replay verified public branch discovery, catalog and home quote, booking idempotency, rescheduling and cancellation, sample collection notification, access to the patient's own signed report, PDF rendering, and zeroing of the viewer's owned PDF buffer on exit.

Emulator evidence under `apps/android/.dart_tool/` includes `android003-fix-device-final-persistence.log` (two native cases and the enclosing PostgreSQL test passed), `android003-fix-lab002-emulator.log` (eight passed), `android003-fix-final-apk-smoke.log` (launch and installed checksum), and `android003-fix-device-final-confirmation.log` (combined timeout, pytest exit 1). QR input for positive interoperability was a web-generated PNG decoded by the native scanner. Physical camera capture remains unverified.

The next cold boot built the integration APK in 238.7 seconds. The API 37 package installer received the full APK and showed a committed session at 90% overall progress. The host timeout elapsed before the first Dart assertion. See `android003-fix-combined-coldboot.log`. The harness now gives build and installation their own bounded time budget. The workflow and restart each receive a separate execution deadline after a fresh fixture handshake. Both completion markers are still required.

A subsequent API 37 boot lost access to its shared Downloads mount during fixture transfer. A fresh Android 11 AOSP emulator accepted the fixture, installed the app and exposed the PDF in the real picker. The first API 30 run stalled on a tap on the PDF title. A standalone picker experiment confirmed that moving keyboard focus to the named document row and pressing Enter returned the selected URI. With the updated automation, the full suite passed unattended. The host also required an actual camera-denial tap. After restarting the process, the app refreshed its session through FastAPI and imported the same encrypted backup. Earlier unsuccessful runs above remain part of the execution history.

## Remaining work

The next release activity is independent staging security and physical-device acceptance of this build. Real SMS and email delivery, operational storage and key management, camera-frame scanning on hardware, and laboratory-approved SOPs still need their respective owners and approved environments. The clinical release switch remains blocked. The existing Health ID QR contract uses a reusable static card with a registry check. Expiry and single-use status do not exist in that contract. ANDROID-004 and ANDROID-005 are separate future implementation milestones.

The previous ANDROID-003 emulator evidence covers public branch discovery, home collection, booking retry, rescheduling, cancellation, encrypted Vite backup import, and signed PDF rendering and cleanup. [ANDROID-003 emulator evidence](AAROGEN_ANDROID_003_E2E_REPORT.md)

[Audit and route contracts](AAROGEN-ANDROID-003-FIX-AUDIT.md) · [Environment configuration](AAROGEN-ANDROID-ENVIRONMENT-CONFIG.md) · [Backup format](AAROGEN-ANDROID-CRYPTO-BACKUP-COMPATIBILITY.md) · [Build-size analysis](AAROGEN-ANDROID-003-FIX-BUILD-SIZE.md) · [APK checksums](AAROGEN-ANDROID-003-FIX-SHA256.md)
