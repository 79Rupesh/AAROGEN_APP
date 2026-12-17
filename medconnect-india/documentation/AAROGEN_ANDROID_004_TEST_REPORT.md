# ANDROID-004 | Verification log | 12 December 2026

Commands ran from medconnect-india unless specified. Each parity runner creates a loopback PostgreSQL cluster with disposable credentials and cleans it up. The runner uses PG_BINDIR pointing to PostgreSQL 18. Flutter uses the Android Studio JBR. No test inputs, patient values, access tokens or passphrases are needed in this report.

| Command | Exit | Evidence |
| --- | --- | --- |
| python -u backend-nest/test/run_parity.py --auth004 | 0 | Repeated with PYTEST_ADDOPTS=-rs. 177 passed, 31 PHR / VAULT skips requiring their isolated schema. Clinical diagnostic 1 passed. NestJS 32 passed. Includes SECURITY-001, MFA, limiter and logging cases. |
| python -u backend-nest/test/run_parity.py --branch-review | 0 | 6 passed plus the restricted-role design rehearsal, multiple labs and branch evidence. |
| python -u backend-nest/test/run_parity.py --vault002 | 0 | 98 passed, public relation and ACL snapshots unchanged. First run exited 1 with 97 passes because the historical fixture lacked the MFA table. The runner now installs the real standalone 0025 factor schema before taking the comparison snapshot. |
| python -u backend-nest/test/run_parity.py --lab002 | 0 | Initial suite 8 passed before the new doctor scenario. Added backend/tests/lab002_acceptance.py::test_android004_doctor_session_and_consent. PYTEST_ADDOPTS="-k android004 -s" then passed 1 with 8 deselected. Full device runs recorded separately. |
| python -u backend-nest/test/run_parity.py --android002 | 0 | 30 Python tests and both Flutter live FastAPI tests passed. Includes JWT rotation and revocation, registration and synthetic provider recovery. |
| frontend-vite • npm.cmd test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 | 0 | 15 files, 63 passes. First run exited 1, 11 doctor tests lacked the newly required MFA status response. The existing widget fixtures now declare an authenticated test session. Real enrollment is checked separately. |
| frontend • npx.cmd --no-install tsc --noEmit --incremental false | 0 | Passed before and after the Next.js doctor verification component. |
| frontend • npm.cmd run lint | 0 | No ESLint warnings or errors. The existing Next lint command prints a deprecation notice. |
| apps/android • flutter analyze --no-pub | 0 | Final run clean. Earlier exits 1 identified missing braces and an unused integration-test import. |
| apps/android • flutter test --no-pub --concurrency=1 --reporter expanded | 0 | 44 passed, 2 skipped in this invocation. Both live tests passed through --android002. Includes the real OpenSSL TLS test, wrong pin before HTTP, user binding, grant expiry, Hindi label, small screen, tablet-size viewports, landscape, PDF controls and duplicate submission checks. |

During development, focused widget runs exposed an unstubbed device signal channel and an incorrect expectation for a combined attribution and unsigned label. The tests now use an explicit device fixture and check the entire displayed attribution. A full Flutter run also failed after removing a silent return from certificate generation. The test now supplies its own temporary OpenSSL config. The isolated TLS test and subsequent full suite succeeded.

The local diagnostic logs are ignored build intermediates under apps/android/.dart_tool/android004-*.log. The durable evidence is this report plus reproducible tests in source. No production Redis, credentials, real notifications, live device attestation, hardware analyzer, release-only R8 behavior or production clinical SOP was exercised.


## Final regression evidence

The final Flutter suite included three viewer cases at small portrait, landscape and tablet viewport sizes. Its 44 passes include the integrity and TLS tests. The earlier 43-pass run preceded the new timeline regression. The two live-only contract cases ran separately through --android002. A real browser and Android were required for the report scenarios.

| Environment flags for python -u backend-nest/test/run_parity.py --lab002 | Exit | Result |
| --- | --- | --- |
| AAROGEN_ANDROID004_EMULATOR=emulator-5556, PYTEST_ADDOPTS=-s | 0 | 9 passed, 4 warnings, 501.30 s. The embedded Flutter doctor integration case passed. |
| AAROGEN_ANDROID003_EMULATOR=emulator-5556, PYTEST_ADDOPTS="-s -k chromium" | 0 | 1 selected case passed, 8 deselected, 4 warnings, 425.47 s. The embedded patient integration case passed. |

Use only one emulator mode per invocation. The patient test checked login, 14-digit Health ID and card type, approved directory, home collection availability, reservation replay, cancellation, report history, encrypted browser backup, signed PDF display, cleanup and logout. The full --lab002 suite also covered home custody and quality policy transitions. See [the acceptance report](AAROGEN_ANDROID_004_E2E_REPORT.md) for earlier failed test attempts, corrections and boundaries.


## Android patient and key regression

With AAROGEN_ANDROID003_FIX_EMULATOR=emulator-5556 and PYTEST_ADDOPTS=-s, python -u backend-nest/test/run_parity.py --android003-fix exited 0. One host test passed in 574.22 seconds with 6 warnings. Its nested Flutter runs passed one initial test in 2 min 27 s and one restart test in 25 s. These are nested checks, not independent counts to add to the host totals.

The first attempt exited 1 because this API 30 image did not support pm clear-permission-flags. The runner now verifies the camera permission is denied and is not fixed when that setup command fails. It still requires observing and denying the live permission prompt. The suite fails if it cannot exercise this prompt.


## Installed 0.4.0+5 verification

With the original debug artifact installed and PG_BINDIR set, run from medconnect-india in a fresh PowerShell process.

```powershell
$env:AAROGEN_ANDROID004_EMULATOR='emulator-5556'
$env:AAROGEN_ANDROID004_INSTALLED='1'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

Exit 0 with 1 passed, 8 deselected and 4 warnings in 276.04 s. The chromium filter chooses the browser and packaged APK scenario. The full nine-case run was separate. A mismatched APK digest would abort this check. The Android UI driver verified login, MFA, dashboard, authorized patient search screen and logout. ActivityManager launch waits timed out on the three cold starts. The app displayed later each time. See AAROGEN_ANDROID_004_APK_BUILD.md for timings and exact build flags. No sensitive screen text is included in this evidence.


## Final review

A final test-only change in apps/android/test/doctor004_test.dart exercised the merged timeline with a duplicate final report, another tenant, a mismatched grant and an unreleased record. Only the correct signed report metadata appeared once. The widget test filtered by date and removed the open patient's timeline during the next consent recheck after revocation. This test uses synthetic metadata. Actual signature checking belongs to the separate full-stack PDF case.

Rerunning flutter test --no-pub --concurrency=1 --reporter expanded exited 0 in 67 seconds with 44 passed and 2 live-runner skips. flutter analyze --no-pub exited 0 with no issues in 79.9 seconds. The added test is outside the packaged runtime. The existing debug artifact still matched its published hash. The closure index references all 17 requested reports.
