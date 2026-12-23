# QA-FINAL-001 · Run ledger

**TEST ONLY · 21–22 December 2026.** Timings are elapsed Windows wall seconds including process startup, contention and interruptions. They are not latency benchmarks. Each row is a run. Many suites repeat tests. Do not add their counts as unique coverage. A dash means the command did not emit a unit count. A zero exit for a script means its own assertions completed. The exit status takes precedence over partial totals.

Local evidence is under D:/AarogenDev/hp-local/logs/qaf1-<id>.log. The sanitized run index with full file digests is under qa-final-001/reports/qa-runs.json. Raw logs, live values, temporary TLS fixtures and user identifiers are excluded from the exports.

| ID | Exit | Seconds | Pass | Fail or error | Skip | Deselected | Invocation |
|---|---:|---:|---:|---:|---:|---:|---|
| contracts | 0 | 8 | — | — | — | — | python scripts/release001_inventory.py contracts "$qa\reports\api" |
| preflight | 0 | 1 | — | — | — | — | python scripts/staging_preflight.py --allow-testing |
| manifest | 0 | 1 | 7 | 0 | 0 | 0 | python scripts/test_release001_manifest.py |
| exporttests | 0 | 1 | 3 | 0 | 0 | 0 | python scripts/test_export_clean_source.py |
| apkmeasure | 0 | 0 | 4 | 0 | 0 | 0 | python scripts/test_android007_measure.py |
| gateway | 0 | 4 | 14 | 0 | 0 | 0 | lab-gateway · python -m pytest -q -p no:cacheprovider |
| branch | 0 | 35 | 6 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --branch-review |
| pub | 0 | 12 | — | — | — | — | flutter.bat pub get --offline --enforce-lockfile |
| analyze | 0 | 122 | — | — | — | — | flutter.bat analyze --no-pub |
| vault | 0 | 129 | 98 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --vault002 |
| vci | 0 | 46 | — | — | — | — | npm.cmd ci --offline --ignore-scripts --no-audit --no-fund |
| before | 1 | 20 | 0 | 8 | 0 | 0 | npm.cmd test -- src/test/qaFinal001.test.tsx --maxWorkers=1 --no-file-parallelism |
| flutter | 0 | 122 | 85 | 0 | 2 | 0 | flutter.bat test --no-pub --reporter expanded --concurrency=1 |
| android | 0 | 63 | 32 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --android002 |
| auth | 0 | 197 | 257 | 0 | 46 | 0 | python -u backend-nest/test/run_parity.py --auth004 |
| staging | 0 | 90 | — | — | — | — | python backend/tests/run_staging001_acceptance.py |
| vqa | 0 | 111 | 8 | 0 | 0 | 0 | npm.cmd test -- src/test/qaFinal001.test.tsx --maxWorkers=1 --no-file-parallelism |
| vts | 0 | 4 | — | — | — | — | npm.cmd run typecheck |
| vlint | 0 | 71 | — | — | — | — | npm.cmd run lint |
| admin | 1 | 230 | — | — | — | — | python -u backend/tests/run_admin001_chromium.py |
| SECURITY001 | 0 | 160 | 8 | 0 | 0 | 0 | AAROGEN_SECURITY001_ONLY=1 · python -u backend-nest/test/run_parity.py --lab002 |
| field | 0 | 368 | 3 | 0 | 0 | 8 | python -u backend-nest/test/run_parity.py --lab002 · -k "field_custody or qa_final or named_bench" |
| CLINICAL004 | 0 | 232 | 1 | 0 | 0 | 0 | AAROGEN_CLINICAL004_ONLY=1 · python -u backend-nest/test/run_parity.py --lab002 |
| navcontract | 1 | 1 | — | — | — | — | node --experimental-strip-types --input-type=module -e [12 role decisions] |
| CLINICAL005 | 0 | 258 | 3 | 0 | 0 | 0 | AAROGEN_CLINICAL005_ONLY=1 · python -u backend-nest/test/run_parity.py --lab002 |
| navfixed | 0 | 1 | — | — | — | — | node --experimental-strip-types --input-type=module -e [12 role decisions] |
| vtest | 1 | 886 | 74 | 3 | 0 | 0 | npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 |
| GATEWAY002 | 1 | 3407 | 8 | 1 | 0 | 0 | AAROGEN_GATEWAY002_ONLY=1 · python -u backend-nest/test/run_parity.py --lab002 |
| driver | 0 | 4395 | — | — | — | — | flutter.bat build apk --debug --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart |
| vite | 0 | 3246 | — | — | — | — | npm.cmd run build -- --outDir "$qa\vite" |
| vpack | 0 | 3 | — | — | — | — | python scripts/release001_web.py vite "$qa\vite" "$qa\packages\AAROGEN-Vite-0.1.0-QA-FINAL-001-TEST-ONLY.zip" |
| navbefore | 0 | 18 | 10 | 0 | 0 | 0 | npm.cmd test -- src/test/qaFinal001.test.tsx --maxWorkers=1 --no-file-parallelism |
| tauth | 0 | 3858 | 257 | 0 | 46 | 0 | python -u backend-nest/test/run_parity.py --auth004 |
| ANDROID006 | 0 | 121 | 11 | 0 | 0 | 0 | AAROGEN_ANDROID006_ONLY=1 · python -u backend-nest/test/run_parity.py --lab002 |
| tvault | 0 | 151 | 98 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --vault002 |
| lab | 0 | 137 | 11 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --lab002 |
| finalvtest | 0 | 96 | 79 | 0 | 0 | 0 | npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 |
| finalvts | 0 | 1 | — | — | — | — | npm.cmd run typecheck |
| finalvlint | 0 | 9 | — | — | — | — | npm.cmd run lint |
| finalvite | 0 | 15 | — | — | — | — | npm.cmd run build -- --outDir "$qa\vite-final" |
| finalvpack | 0 | 0 | — | — | — | — | python scripts/release001_web.py vite "$qa\vite-final" "$qa\packages\AAROGEN-Vite-0.1.0-QA-FINAL-001-FINAL-TEST-ONLY.zip" |
| integration | 0 | 166 | 68 | 0 | 1 | 0 | python -u backend-nest/test/run_parity.py --backend-integration · QA_FINAL_WEB=1 |
| admin2 | 0 | 214 | — | — | — | — | python -u backend/tests/run_admin001_chromium.py |
| gatewayagain | 0 | 68 | 9 | 0 | 0 | 0 | AAROGEN_GATEWAY002_ONLY=1 · python -u backend-nest/test/run_parity.py --lab002 |
| nprep | 0 | 1 | — | — | — | — | python scripts/release001_web.py prepare "$qa\src\next-fixed" |
| nci | 0 | 35 | — | — | — | — | npm.cmd ci --offline --ignore-scripts --no-audit --no-fund |
| gui | 0 | 158 | 3 | 0 | 0 | 0 | AAROGEN_DESKTOP001_ONLY=1, NATIVE_ACCEPTANCE_001=1, BIFIX_HTTPS=1 · python -u backend-nest/test/run_parity.py --lab002 |
| branch2 | 1 | 35 | 0 | 7 | 0 | 0 | python -u backend-nest/test/run_parity.py --branch-review |
| exportnew | 0 | 1 | 4 | 0 | 0 | 0 | python scripts/test_export_clean_source.py |
| branch3 | 0 | 35 | 7 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --branch-review |
| newdriver | 0 | 262 | — | — | — | — | flutter.bat build apk --debug --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart |
| dtest | 0 | 4 | 5 | 0 | 0 | 0 | apps/desktop · npm.cmd test |
| dweb | 0 | 7 | — | — | — | — | apps/desktop · npm.cmd run build |
| drust | 0 | 62 | 10 | 0 | 0 | 0 | cargo.exe test --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol |
| newnext | 0 | 79 | — | — | — | — | npm.cmd run build |
| dlint | 0 | 12 | — | — | — | — | cargo.exe clippy --locked --manifest-path src-tauri/Cargo.toml --features custom-protocol --all-targets -- -D warnings |
| ntest | 0 | 0 | 5 | 0 | 0 | 0 | node test_keystore_crypto.mjs |
| ntypes | 0 | 11 | — | — | — | — | node node_modules/typescript/bin/tsc --noEmit --incremental false |
| nts | 0 | 12 | — | — | — | — | node node_modules/typescript/bin/tsc --noEmit --incremental false |
| nlint | 0 | 11 | — | — | — | — | npm.cmd run lint |
| nlint2 | 0 | 19 | — | — | — | — | npm.cmd run lint |
| ncrypto | 0 | 0 | 5 | 0 | 0 | 0 | node test_keystore_crypto.mjs |
| npackage | 0 | 190 | — | — | — | — | python scripts/release001_web.py next "$qa\src\next-fixed\.next" "$qa\packages\AAROGEN-Next-0.1.0-QA-FINAL-001-TEST-ONLY.zip" |
| integration2 | 1 | 214 | 68 | 1 | 1 | 0 | python -u backend-nest/test/run_parity.py --backend-integration · QA_FINAL_WEB=1 |
| phrbefore | 1 | 24 | 0 | 4 | 0 | 0 | npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism |
| combo | 0 | 877 | 7 | 0 | 0 | 10 | python -u backend-nest/test/run_parity.py --lab002 · emulator, gateway and TLS profile below |
| phrtest | 0 | 22 | 7 | 0 | 0 | 0 | npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism |
| phrtype | 0 | 2 | — | — | — | — | npm.cmd run typecheck |
| phrlint | 0 | 15 | — | — | — | — | npm.cmd run lint |
| phrviewer | 1 | 18 | 7 | 1 | 0 | 0 | npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism |
| phrviewer2 | 0 | 26 | 8 | 0 | 0 | 0 | npm.cmd test -- src/test/qaFinalPhr.test.tsx --maxWorkers=1 --no-file-parallelism |
| patientdevice | 0 | 460 | 3 | 0 | 0 | 0 | python -u backend-nest/test/run_parity.py --android003-fix · AAROGEN_ANDROID003_FIX_SCOPE=all, emulator-5556 |
| vfull | 1 | 191 | 86 | 1 | 0 | 0 | npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 |
| vtypes | 0 | 6 | — | — | — | — | node node_modules/typescript/bin/tsc --noEmit -p tsconfig.app.json |
| vquality | 0 | 7 | — | — | — | — | npm.cmd run lint |
| vaccept | 0 | 13 | — | — | — | — | npm.cmd run build -- --mode qa-final001 --outDir "$qa/vite-accepted" |
| vapackage | 0 | 1 | — | — | — | — | python scripts/release001_web.py vite "$qa/vite-accepted" "$qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-TEST-ONLY.zip" |
| standard | 0 | 42 | — | — | — | — | npm.cmd run build -- --outDir $qa/vite-standard |
| standardpack | 0 | 1 | — | — | — | — | python scripts/release001_web.py vite $qa/vite-standard $qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-TEST-ONLY.zip |
| integration3 | 0 | 272 | 70 | 0 | 1 | 0 | python -u backend-nest/test/run_parity.py --backend-integration · QA_FINAL_WEB=1 |
| vfull2 | 0 | 313 | 87 | 0 | 0 | 0 | npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 |
| vtypes2 | 0 | 7 | — | — | — | — | node node_modules/typescript/bin/tsc --noEmit -p tsconfig.app.json |
| vquality2 | 0 | 5 | — | — | — | — | npm.cmd run lint |
| vaccept2 | 0 | 17 | — | — | — | — | npm.cmd run build -- --mode qa-final001 --outDir "$qa/vite-accepted-r2" |
| vapackage2 | 0 | 0 | — | — | — | — | python scripts/release001_web.py vite "$qa/vite-accepted-r2" "$qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-R2-TEST-ONLY.zip" |
| standard2 | 0 | 16 | — | — | — | — | npm.cmd run build -- --outDir $qa/vite-standard-r2 |
| standardpack2 | 0 | 0 | — | — | — | — | python scripts/release001_web.py vite $qa/vite-standard-r2 $qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-R2-TEST-ONLY.zip |
| operations | 0 | 263 | 1 | 0 | 0 | 10 | AAROGEN_DESKTOP002_LIVE=1 · python -u backend-nest/test/run_parity.py --lab002 -k chromium |
| directory | 0 | 53 | 3 | 0 | 0 | 69 | python -u backend-nest/test/run_parity.py --backend-integration · -k qa_final |
| integration4 | 1 | 234 | 70 | 1 | 1 | 0 | python -u backend-nest/test/run_parity.py --backend-integration · QA_FINAL_WEB=1 |
| roles | 1 | 94 | 0 | 1 | 0 | 10 | QA_FINAL_ROLES=1 · python -u backend-nest/test/run_parity.py --lab002 · -s -rs -k chromium |
| qcview | 1 | 18 | 0 | 1 | 0 | 0 | npm.cmd test -- src/test/qaFinalQuality.test.tsx --maxWorkers=1 --no-file-parallelism |
| qcview2 | 0 | 16 | 1 | 0 | 0 | 0 | npm.cmd test -- src/test/qaFinalQuality.test.tsx --maxWorkers=1 --no-file-parallelism |
| integration5 | 0 | 215 | 71 | 0 | 1 | 0 | python -u backend-nest/test/run_parity.py --backend-integration · QA_FINAL_WEB=1 |
| roles2 | 0 | 341 | 1 | 0 | 0 | 10 | QA_FINAL_ROLES=1 · python -u backend-nest/test/run_parity.py --lab002 · -s -rs -k chromium |
| vfull3 | 1 | 449 | 86 | 2 | 0 | 0 | npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 |
| vtypes3 | 0 | 11 | — | — | — | — | node node_modules/typescript/bin/tsc --noEmit -p tsconfig.app.json |
| vquality3 | 0 | 9 | — | — | — | — | npm.cmd run lint |
| vaccept3 | 0 | 96 | — | — | — | — | npm.cmd run build -- --mode qa-final001 --outDir "$qa/vite-accepted-r3" |
| vapackage3 | 0 | 1 | — | — | — | — | python scripts/release001_web.py vite "$qa/vite-accepted-r3" "$qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-R3-TEST-ONLY.zip" |
| standard3 | 0 | 46 | — | — | — | — | npm.cmd run build -- --outDir $qa/vite-standard-r3 |
| standardpack3 | 0 | 1 | — | — | — | — | python scripts/release001_web.py vite $qa/vite-standard-r3 $qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-R3-TEST-ONLY.zip |
| labvite | 0 | 29 | — | — | — | — | npm.cmd run build -- --mode lab002 --outDir "$qa/vite-lab002-r3" |
| labpackage | 0 | 1 | — | — | — | — | python scripts/release001_web.py vite "$qa/vite-lab002-r3" "$qa/packages/AAROGEN-Vite-0.1.0-QA-FINAL-001-LAB-R3-TEST-ONLY.zip" |
| vfull4 | 0 | 215 | 88 | 0 | 0 | 0 | npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 |

## Reproduction and exceptions

Run in the repository with scripts/Use-AarogenDev.ps1 and existing local dependencies. Set TEMP, TMP and TMPDIR to the isolated D test-databases directory. The parity runner provisions disposable PostgreSQL and migrates it. Never point the tests at a personal, staging or production cluster. For QA_FINAL_TRACE use an existing qa-final-traces directory only with aarogen_auth004_test. The branch-review mode uses a different disposable database and runs without tracing.

The original admin server was not ready before its deadline. The first Vite suite had three timed-out DOM lookups. The first gateway workflow lacked samples after a long interruption. Its original status was not recorded. Setup now checks HTTP status before accessing samples. branch2 failed before assertions because the observer rejected the other database. The retry uses the original branch profile. before and navcontract are deliberate reproductions. navbefore ran after the navigation correction. The two six-role decisions in src/test/qaFinal001.test.tsx reproduce the 12 pairs. The first Vite package is superseded. The first Android driver certificate expired and was replaced.

Use offline frozen dependencies in D mirrors of frontend-vite, frontend and apps/android. ntest, nts and nlint refer to the prior Next mirror. ncrypto, ntypes and nlint2 target the updated build. Use scripts/release001_web.py to package the output after each build. RELEASE001_WEB_ROOT points to qa-final-001. Use only local Chromium and the verified Nginx executable. The second web run expects src/next-fixed/.next/standalone and vite-final.

Native tests use an empty AAROGEN_TEST_ONLY_API30 on emulator-5556. Use backend/tests/integration_device.py to issue a new temporary certificate for a fresh directory under TEMP named aarogen-device-<32 lowercase hex digits>. Set BIFIX_DEVICE_RUN to that path, build integration_test/stage_device.dart and verify device.apk by digest before and after install. The combo profile sets PYTEST_ADDOPTS to -s -rs -k chromium. Set BIFIX_HTTPS, NATIVE_ACCEPTANCE_001, AAROGEN_CLINICAL005_BROWSER, AAROGEN_CLINICAL005_LIVE, AAROGEN_ANDROID006_LIVE, AAROGEN_ANDROID007_LIVE, AAROGEN_GATEWAY002_LIVE, NATIVE_PAYMENT_FAILURES, CA001_LIVE and NATIVE_ANDROID_SIGNUP to 1. Set AAROGEN_ANDROID005_EMULATOR and AAROGEN_ANDROID_TEST_EMULATOR to emulator-5556. Use AAROGEN_TEST_ANDROID_ROOT for the verified mirror and AAROGEN_DESKTOP_TEST_EXE for the isolated installed TEST ONLY executable. Keep the loopback TLS port exclusive.

AUTH-004 uses its own schema rehearsal and separate Nest tests. Its skips include tests reserved for other profiles. Dedicated vault, Android, clinical, branch and integration runs are recorded independently. Redis service testing requires an available binary. Neither a skip nor a deselection counts as a pass.

## Interpretation of the additional runs

integration counted page entry and identified patient API errors without asserting every response. integration2 added strict API assertions and stopped at the timeline. phrbefore contains four deliberate reproductions. The corrected QA web build uses vite-accepted with mode qa-final001. Normal builds do not enable the sandbox PHR client.

Android host tests and emulator integration output may appear alongside a pytest summary in one row. AUTH totals combine Python regression, one diagnostic and Nest. See qa-runs.json for per-run digests. Local source paths and invocation strings use the D mirrors described above.

The initial phrviewer test could not open a stored document. The amended listing and viewer passed phrviewer2. vfull then caught loss of the original file name in the upload confirmation. The second build preserves the original name in the local confirmation while the list comes from the server. Its two R2 ZIPs supersede the earlier QA Vite candidates. Use vite-accepted-r2 for the final loopback test. The QA vault uses vault_fixtures.services only in the explicit disposable web test.

The patientdevice profile runs both native and restart tests using the existing TEST ONLY emulator after closing the combined test and verifying the package. The Android host executable is the integration test build. The Windows operations profile sets BIFIX_HTTPS, AAROGEN_CLINICAL005_BROWSER and AAROGEN_DESKTOP002_LIVE to 1 with the test executable above.

Integration3 used the initial QA candidate. Integration4 used R2 and completed the browser checks, but the new billing projection test supplied incomplete TEST ONLY settings. Settings validation rejected it. The directory run used the existing api_env fixture with the isolated origin and host allowlists. Integration5 reruns the full integration selection against R2. Redis outage handling and the missing real Redis server are separate results.

The roles run sets QA_FINAL_ROLES=1 and PYTEST_ADDOPTS to -s -rs -k chromium for the existing isolated laboratory browser fixture. It reuses the normal doctor and lab sign-in and step-up flows. Workspace markers contain only static route names and outcomes. No independent professional review or physical device is represented by a marker.

The initial roles assertion treated all 403s as unexpected. The test actor had only branch-specific DRAFT authority. The UI concealed the evidence denial as an empty result. qcview reproduces the false empty state. The revised role test requires the specific 403s and positive responses for independent DRAFT and APPROVE roles, with no extra permissions. R3 includes the QC display correction and an additional lab002 sandbox package.

The first roles run emitted its failed marker to the console while Windows prevented append to its log. To reproduce this ledger for the archived logs only, pass roles,1,94 as a second argument. The log retains its original failed pytest summary. The process exit and elapsed seconds come from the terminal. All other markers are read from files.

vfull3 ran alongside the lab browser. Two web003VerifySecurity lookups failed to reach the requested report and decrypt control before their DOM waits ended. Those attempts did not complete the denial and integrity assertions. vfull4 repeats the full command without changing the tests, timing or security expectations. Keep both results for stability review.
