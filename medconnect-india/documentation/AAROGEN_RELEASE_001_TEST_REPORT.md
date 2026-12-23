# RELEASE-001 · Test report

21 December 2026 · Windows · synthetic data only. Exit codes refer to command processes. Counts overlap across harnesses and reruns. They must not be summed. Run summaries in the evidence ZIP contain numeric status and duration only. A null exit indicates an interrupted process. Prior logs stay private.

## Environment and commands

Start in medconnect-india, dot-source scripts/Use-AarogenDev.ps1, point process TEMP, TMP and TMPDIR at the D profile's test-databases folder and disable Python bytecode. Use a clean process per group to avoid carrying flags. `P` below expands to `python -u backend-nest/test/run_parity.py`. Every invocation uses a fresh disposable database. `R` denotes `D:\AarogenDev\hp-local\release-001`. Use fresh output paths for a repeat.

| Command or constrained environment | Exit | Actual outcome |
|---|---:|---|
| P --auth004 with PYTEST_ADDOPTS=-rs | 0 | Final run after all fixture edits included the nine release tests. 224 passed, 46 skipped and 13 warnings on historical 0019. Separate clinical diagnostic 1 passed. Nest 32 passed, 0 failed. The earlier 215-pass run overlaps. |
| P --vault002 | 0 | 98 passed, 4 warnings |
| P --branch-review | 0 | Six passed and post-test catalog and data-chain assertions passed. First run returned 1 after six tests due to the historical empty-catalog assumption. |
| AAROGEN_TEST_ANDROID_ROOT set to the checked mirror, P --android002 | 0 | 30 backend and two live contract tests passed. First attempt returned 1 with 29 passed and one 403 where a test still expected access immediately after self-enrollment. |
| P --backend-integration | 0 | 68 passed, 1 skipped, 10 warnings. No redis-server binary. |
| RELEASE001_WEB_ROOT=R, P --backend-integration | 0 | Same 68 passed and 1 skipped on repeat. Extra Chromium smoke inside TLS test passed. |
| P --lab002 | 0 | 10 passed, 4 warnings |
| AAROGEN_CLINICAL004_ONLY=1, P --lab002 | 0 | 1 passed, 4 warnings |
| AAROGEN_CLINICAL005_ONLY=1, P --lab002 | 0 | 3 passed, 4 warnings |
| AAROGEN_GATEWAY002_ONLY=1, P --lab002 | 0 | 9 passed, 5 warnings, includes independent professional decisions and observation history |
| AAROGEN_ANDROID006_ONLY=1, P --lab002 | 0 | 11 passed, 4 warnings. Includes consent and notifications. |
| AAROGEN_SECURITY001_ONLY=1, P --lab002 | 0 | 8 passed, 4 warnings |
| In backend, python -m pytest tests/test_security_004.py tests/test_security_001_hardening.py -q -p no:cacheprovider | 0 | 8 passed, 4 warnings. The run including tests/test_release_001.py had 17 passes including nine release tests. |
| python -u backend/tests/run_admin001_chromium.py | 0 | Browser admin acceptance completed |
| ENVIRONMENT=testing, python scripts/staging_preflight.py --allow-testing | 0 | Single 0037 head and strict YAML passed |
| ENVIRONMENT=testing, python backend/tests/run_staging001_acceptance.py | 0 | Workflow, security, recovery and restore passed. Zero unbalanced journal entries. |
| AAROGEN_DESKTOP_TEST_EXE set to the verified installed debug executable, NATIVE_ACCEPTANCE_001=1, BIFIX_HTTPS=1, AAROGEN_DESKTOP001_ONLY=1, P --lab002 | 0 | 3 passed, 4 warnings. Desktop GUI and financial integrity. |
| In lab-gateway, python -m pytest -q -p no:cacheprovider | 0 | 14 passed |
| python scripts/package_gateway002.py <fresh-output.pyz> twice and python <output.pyz> --profile <name> | 0 | Equal digests and four separate profiles passed. See [gateway](AAROGEN_RELEASE_001_GATEWAY_BUILD.md). |
| python scripts/release001_inventory.py dependencies R/reports/sbom and contracts R/reports/api | 0 | 8 inventories, 5 schemas, route index. First contracts attempt exited 1 due to gateway import path, corrected and rerun. |
| python -m pip check and ruff check --no-cache --select S backend/app lab-gateway/aarogen_gateway | 0 | No reported conflicts or selected static findings |
| python scripts/test_release001_manifest.py | 0 | 7 passed after expansion from 5. Valid, tampered, missing, added, incomplete, unsafe and incomplete ABI cases. |
| python scripts/test_export_clean_source.py and python scripts/test_android007_measure.py | 0 | 3 and 4 passed respectively |
| python backend/app/core/release_gate.py <target> | 0 or 2 | Matching local environments returned 0 with no deployment authorization. Staging and production returned the required 2, with 4 and 16 blockers. |

## Web and desktop

Both isolated web folders used `npm.cmd ci --ignore-scripts --no-audit --no-fund --prefer-offline`. Both exited 0. Initial registry results and repeated audit commands appear in [security scan](AAROGEN_RELEASE_001_SECURITY_SCAN.md).

| Directory and command | Exit | Result |
|---|---:|---|
| Next, node node_modules/typescript/bin/tsc --noEmit --incremental false | 0 | Type check |
| Next, npm.cmd run lint and node test_keystore_crypto.mjs | 0 | Lint passed, five checks passed |
| Next, API_INTERNAL_URL=http://backend:8000 npm.cmd run build | 0 | 127 generated pages |
| Vite, npm.cmd run typecheck and npm.cmd run lint | 0 | Both passed |
| Vite, npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 | 0 | 69 passed across 17 files |
| Vite, npm.cmd run build -- --outDir R/vite | 0 | Built with main chunk size warning |
| python scripts/release001_web.py next R/src/frontend/.next <next.zip> and corresponding vite R/vite <vite.zip> | 0 | 2,877 and 4 archive entries |
| python scripts/release001_links.py R/packages | 0 | 178 plus two distinct HTML references resolved. Initial unmatched /_next/image resolved by validating its actual optimized image source. |
| Desktop, npm.cmd test and npm.cmd run build | 0 | 5 passed, TypeScript and web assets built |
| Desktop, locked Rust tests and Clippy with warnings denied, Tauri debug and release NSIS, MSI | 0 | 10 Rust passes. Exact commands, install and restart outcomes in [Windows build](AAROGEN_RELEASE_001_WINDOWS_BUILD.md). |

## Android

| Command in the isolated Flutter mirror unless stated | Exit | Result |
|---|---:|---|
| flutter.bat pub get --offline --enforce-lockfile and flutter.bat analyze --no-pub | 0 | Locked dependencies matched and analyzer passed |
| flutter.bat test --no-pub --reporter expanded --concurrency=1 | 0 | 85 passes, 2 explicitly skipped live contract cases. First attempt exited 1 because the mirror lacked scripts/android007_tls_fixture.py. Included the fixture and reran. |
| flutter.bat build apk --debug --no-pub and --profile --no-pub | 0 | Universal APKs built |
| flutter.bat build apk --release and flutter.bat build appbundle --release | 0 | First attempts with --no-pub exited 1 from stale integration_test plugin registration. Regenerated by Flutter in each mode, lockfile checked. |
| From project root, powershell.exe -NoProfile -NonInteractive -File scripts/Test-Release001Android.ps1 -OutputRoot R | 0 | After an interrupted validation, APK checks and AAB signing, identity and architecture passed. A separate early profile checker expected debug HTTP exceptions. The revised checker requires strict profile networking. |
| flutter.bat build apk --debug --target-platform android-x64 --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://10.0.2.2:18081 | 0 | First attempt interrupted, repeat completed. Temporary welcome-only test binary. |

| python backend/tests/integration_device.py, then flutter.bat build apk --debug --target-platform android-x64 --dart-define-from-file=<private-directory>/defines.json -t integration_test/stage_device.dart | 0 | Pinned harness built. No keys or test profiles in packages. |
| python scripts/native001_measure.py guard <apk> <digest> and welcome <apk> <digest> | 0 | Three trials per mode, 18 launches, zero crash or ANR events within the measurements |
| Disposable ANDROID-002 live account and bearer contract tests via P --lab002 using NATIVE_ANDROID_SIGNUP=1 | 0 for Flutter contracts | The two tests skipped by the default Flutter suite passed in their own FastAPI context. Keep the original 85/2 result. |

## Combined native exercise

Use the project's dedicated API 30 AVD on emulator-5556 only. Check the D-drive mirror byte for byte and verify the installed test driver digest first. Set BIFIX_DEVICE_RUN to a new private aarogen-device-<32 random hex digits> directory under the D process temp folder when preparing the TLS driver. The binary is short-lived. Do not repackage it. Use AAROGEN_TEST_ANDROID_ROOT for the mirror and AAROGEN_DESKTOP_TEST_EXE for the verified test installation. The emulator selectors AAROGEN_ANDROID005_EMULATOR and AAROGEN_ANDROID_TEST_EMULATOR must both be emulator-5556.

The exact selector was `PYTEST_ADDOPTS="-s -rs -k chromium"` with `P --lab002`. The following opt-ins were 1 within the disposable runner. LIVE here selects software interaction with synthetic services only.

```text
NATIVE_ACCEPTANCE_001 BIFIX_HTTPS NATIVE_ANDROID_SIGNUP NATIVE_PAYMENT_FAILURES
AAROGEN_CLINICAL005_BROWSER AAROGEN_CLINICAL005_LIVE AAROGEN_ANDROID006_LIVE
AAROGEN_ANDROID007_LIVE AAROGEN_GATEWAY002_LIVE CA001_LIVE
```

The account suite ran four passing Android tests including language, welcome, synthetic verification and recovery, login, workspace, logout, secure credential rotation, session controller restart and revocation. The controller restart is an in-app reconstruction. A new process was also launched during the separate financial scenario. The tests used isolated outboxes exclusively.

The first combined run returned 1 with nine deselected. It reached signed report review and stopped on an Android network error at DoctorRepository.profile during vault access. The same driver and security checks were retried on a fresh disposable database. The second command returned 0 with **one selected test passed, nine deselected, four warnings** in 460.72 seconds of pytest time (855 seconds for the complete invocation). No automatic retry or exception was added to a clinical operation.

The rerun linked Android registration and reservation, Windows intake, collection, invoice, failed payment and pending order, process restart, single capture, refund and independent approval, web receipt, virtual labels, protected gateway delivery, duplicate and quarantine handling, QC, independent review, escalation hold, report history and V2 signing. Final checks verified linked identity, consent, prescription signature, audit, journal balance, cancelled barcode, mobile receipt and restored database with RLS, ACLs, encrypted data, notices, gateway and Ed25519 versions. The underlying first-run transport failure remains a reliability item.

Offline check — `python scripts/release001_offline.py <welcome.apk> <uppercase-sha256>` returned 0 on rerun. API 30 omitted editable field hints. The first attempt stopped before input, exit 1. The revised runner requires a two-field login form and a masked password control on the designated emulator. The host loopback port was reserved with no listening service. A synthetic submission displayed the connection error and kept the workspace locked. This proves the unavailable-backend UI path. Radio transitions and physical device behavior still need review.

## Interpreting coverage

The final AUTH-004 run printed all 46 skip reasons. Thirty VAULT-002 tests and one PHR-001 test require the separate vault runner. Fifteen require a newer schema than 0019, comprising one each for 0026 clinical, 0030 finance and 0031 admin, two for 0032, four for 0033 and six for 0034. The vault, integration and clinical suites are reported separately above. The integration Redis process skip is additional. No skips have been converted into passes or added to another result.

After final formatting, the seven manifest tests, packaged web link checks and selected Ruff security rules passed again. A local source review flagged a JSON type example inside scripts/test_export_clean_source.py. This is the deliberately rejected dummy service-account file in the archive test. The source checker found no matching key or secret signature there. No exclusions were loosened.

The raw logs are excluded from distribution. See [defects](AAROGEN_RELEASE_001_DEFECT_REGISTER.md) for remaining work. Validate the separated source ZIP with `python scripts/check_gateway002_export.py <source.zip>` and recheck the actual artifact directory with `python scripts/release001_manifest.py R/packages`.
