# ANDROID-007 | Regression evidence

## Test environment and commands

From medconnect-india, use PostgreSQL 18.4 via PG_BINDIR, Python 3.14.6 with project dependencies, Node 24.19.0 and the local Android toolchain. These tests require a dedicated local emulator and isolated test data. Each parity invocation starts in a fresh process and creates a disposable cluster. Reset scenario environment switches between commands. PYTEST_ADDOPTS=-rs was used for skip details and -s for live output. No production connections.

| Invocation | Exit | Observations |
|---|---:|---|
| python -u backend-nest/test/run_parity.py --auth004 | 0 | 177 passed, 32 skipped on the historical 0019 target. Skips require 0026 or a dedicated VAULT database. Clinical diagnostic 1 pass. NestJS node parity 32 passed, 0 skipped. |
| same driver --branch-review | 0 | 6 passed |
| same driver --android002 | 0 | 30 backend passed including critical security checks, 2 Flutter live contract tests passed |
| same driver --vault002 | 0 | 98 passed. Catalog, column and ACL snapshot matched. |
| same driver --lab002 with AAROGEN_CLINICAL004_ONLY=1 | 0 | 1 passed |
| same driver --lab002 with AAROGEN_CLINICAL005_ONLY=1 | 0 | 3 passed |
| same driver --lab002 with AAROGEN_ANDROID006_ONLY=1 | 0 | 9 passed including restricted-role benchmark |
| same driver --lab002 with AAROGEN_CLINICAL005_BROWSER=1 | 0 | 10 passed |
| frontend-vite, npm.cmd run typecheck, npm.cmd run lint, npm.cmd run build | 0 each | Build warned on chunks above 500 kB |
| frontend-vite, npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 | 0 | 66 passed |
| frontend, npx.cmd --no-install tsc --noEmit and npm.cmd run lint | 0 each | No ESLint errors. Next lint deprecation notice. |
| python scripts/test_export_clean_source.py | 0 | 2 passed |

Counts overlap across dedicated suites. No aggregate sum. Final successful rows have zero failures and no reported skips except where stated. AUTH and VAULT use a historical schema in their existing harness. LAB performs upgrade, downgrade and re-upgrade with existing snapshots. The isolated head is 0028_android_006. Python event loop deprecation warnings remain. SECURITY-001 and SECURITY-001-FIX coverage comes from the authentication regression, critical security verification, security_001_integrity_test.dart, security_001_fix_pinning_test.dart, android007_test.dart and android007_tls_test.dart. Hosted scans are separate.

## Android commands

Use one emulator job at a time. The automated clinical run has these PowerShell settings. The chromium selector runs the single integrated case and deselects nine cases covered by the full suite above.

```powershell
$device='emulator-5556'
$env:AAROGEN_ANDROID005_EMULATOR=$device
$env:PYTEST_ADDOPTS='-s -k chromium'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
python -u backend-nest/test/run_parity.py --lab002
```

For the separate patient run and the installed smoke start a fresh shell for each block and define the same dedicated device.

```powershell
$env:AAROGEN_ANDROID003_FIX_EMULATOR=$device
python -u backend-nest/test/run_parity.py --android003-fix
```

```powershell
$env:AAROGEN_ANDROID007_CAMERA='1'
$env:AAROGEN_ANDROID005_EMULATOR=$device
$env:PYTEST_ADDOPTS='-s -k chromium'
$env:AAROGEN_ANDROID005_INSTALLED='1'
$env:AAROGEN_ANDROID007_INSTALLED='1'
python -u backend-nest/test/run_parity.py --lab002
```

## Android results

| Check | Exit | Outcome |
|---|---:|---|
| apps/android, flutter analyze --no-pub | 0 | Clean after lint fix |
| apps/android, flutter test --no-pub --concurrency=1 --reporter expanded | 0 | 79 passed, 2 skipped. Both opt-in live contracts passed separately under --android002. |
| flutter test --no-pub --reporter expanded test/android007_tls_test.dart | 0 | 1 passed |
| Android 005/006/007 and CLINICAL-005 combined chromium run | 0 | 1 Flutter integration test and outer 1 passed, 9 deselected in 408.72 s. V1 and V2 verified, both logouts and revocation passed. |
| --android003-fix, full scope | 0 | 1 outer test passed in 315.34 s and both native launches passed. Real emulator permission denial, picker and PHR ownership, consent, expiry, enrollment, doctor key proof, browser decryption of Android backup and restart import. |
| Installed 007 debug smoke | 0 | 1 passed, 9 deselected in 152 s. Matching installed hash, launch 6833 ms, sign-in, receptionist MFA, branch, desk, inbox, settings, build 10 status and logout. File names and three shared-preference XML files checked twice for selected cleartext markers with no matches. |

The combined run used the actual dynamic app origin and native HTTP. The harness installed the Flutter test target and drove role screens as detailed in UI_ACCEPTANCE. It emitted 243 HTTP sends for the complete case including setup, security probes, read-back, both report versions and logout. No representative load estimate follows from this count. Additional final tests simulate an Android lockout error and a blocked session revalidation. The protected route remained hidden until the response arrived. Neither test uses a real biometric sensor.

The packaged scanner was opened and closed twice after the harness granted virtual CAMERA permission on the designated AVD. The close control appeared within 3156 ms and 4887 ms including ADB delays. The active-client marker was absent at the first sample and present at the second. This is partial initialization evidence. It cannot establish first frame timing or a successful optical decode. The test restored the denied permission on exit.

## Recovered issues and limits

* Baseline probe harness first needed import ordering and unused-import cleanup. It then collected all eight workspace observations through V1. Its later browser publication exceeded 30 seconds, so that attempt is excluded from clinical acceptance. The Playwright amendment response wait now allows 90 seconds. All status, signature, encryption and version assertions remain in place.
* The first new SQL fixture used a placeholder-sensitive modulo expression. Replaced with mod() and reran. The first TLS generator assumed an Encoding.name field and failed. Explicit PEM and DER suffixes corrected that. A braces lint and the Kotlin Gradle Base64 import were fixed.
* The first patient attempt found a previously denied USER_FIXED camera state. The API 30 image lacked clear-permission-flags. On the AAROGEN_TEST_ONLY_API30 app only, Android settings were set to Ask every time. The test continued to require an actual denial prompt.
* Final unit total includes the two additional guard tests after the earlier 77-test run. Integration timings belong to the role harness. The regular packaged entry point has its own checksum and smoke. No manual user testing or physical-device certification. Browser and provider boundaries are described in the other reports.
* Local evidence paths are apps/android/.dart_tool/a007-*.log. The clean source excludes logs and build outputs. Do not publish raw diagnostics. Reproduce with disposable data only.
