# AAROGEN BACKEND INTEGRATION 001 FIX TEST REPORT

15 December 2026 · TEST ONLY · Production BLOCKED

## Run environment

Windows 11 Pro, Python 3.14.6, PostgreSQL 18.4 binaries, Node 24.19.0, Rust 1.100.1 and Nginx 1.30.9. Commands start at the project root in separate PowerShell sessions. The parity runner initializes a new synthetic cluster for each run. All secrets are temporary or test fixtures. Raw logs are excluded from export. Counts across overlapping suites must not be added.

```powershell
$env:PG_BINDIR='D:\Program Files\PostgreSQL\18\bin'
$env:JAVA_HOME='D:\Program Files\Android\Android Studio\jbr'
$env:LOG_LEVEL='WARNING'
$env:Path="$env:USERPROFILE\.cargo\bin;$env:PG_BINDIR;$env:Path"
$env:CARGO_HOME='D:\AarogenDev\cargo-cache'
$env:CARGO_TARGET_DIR='D:\AarogenDev\desktop-target'
$env:CARGO_BUILD_JOBS='2'
$env:npm_config_cache='D:\AarogenDev\npm-cache'
$env:npm_config_audit='false'
$env:npm_config_offline='true'
$sdk=Join-Path $env:LOCALAPPDATA 'Android/Sdk'
$adb=Join-Path $sdk 'platform-tools/adb.exe'
$logs=Join-Path (Get-Location).Path 'apps/android/.dart_tool'
$env:TEMP='D:\AarogenDev\hp-local\tmp'
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
```

## Backend, security and browser

| Command or selected suite | Observed run | Exit |
| --- | --- | --- |
| --backend-integration with BIFIX_NGINX | 23 passed, 1 skipped, 6 warnings in 155.07 s. No local redis-server. Includes SECURITY-001-FIX and hardening, RLS and pool context, isolated startup and real HTTPS | 0 |
| SECURITY001_ONLY | 8 passed, 4 warnings in 24.55 s | 0 |
| CLINICAL004_ONLY | 1 passed in 3.68 s | 0 |
| CLINICAL005_ONLY | 3 passed in 101.97 s | 0 |
| GATEWAY002_ONLY | Initially 2 passed in 60.12 s. 15 Dec repeat 3 passed in 12.61 s including both ASTM-TEST-1 and HL7-TEST-1 ingestion and isolation | 0 |
| ANDROID006_ONLY | Initially 9 passed in 98.66 s. 15 Dec repeat 10 passed in 17.48 s including recovery of one expired job by a fresh restricted worker | 0 |
| --branch-review | 6 passed in 14.09 s, two labs, three branches and rollback | 0 |
| --android002 | 30 passed in 39.57 s, 2 live Flutter contract tests against disposable FastAPI | 0 |
| --vault002 | 98 passed in 218.44 s, isolated PHR schema | 0 |
| --auth004 | 182 passed, 32 skipped in 226.28 s. One test requires 0026, 31 require the isolated PHR or Vault runner. Both separate runners executed above | 0 |
| auth004 diagnostic and Nest | 1 passed in 1.91 s, 32 Node tests passed, 0 skipped | 0 |
| --lab002 baseline | Historical 9/1 retained in the prior handover. This session's unchanged isolated browser rerun passed 10 in 240.12 s | 0 |
| --lab002 HTTPS attempts 1 through 5 | Each 9 passed and 1 failed. In order, HTTPS startup, shared native selector, native profile cleanup, restore metadata/data equality, native profile cleanup. None counted as closure | 1 each |
| HTTPS6 | 9 passed, 1 failed in 504.64 s. Only policy text differed after replay. See [policy comparison](AAROGEN_BACKUP_RESTORE_FULL_ACCEPTANCE.md) | 1 |
| resume15-lab and replay15 | 9 passed and 1 failed each in 97.60 s and 184.23 s. Missing preview with a WebView2 shutdown race, then a 429 after successful previews. See Windows report | 1 each |
| window15 | 9 passed, 1 failed in 155.27 s. HTTP 429 during technician sign-in before pacing the WebView actions | 1 |
| combined15 with BIFIX_DEVICE_RUN and -k chromium | 1 passed, 9 deselected, 4 warnings in 345.12 s. Both Android phases, Windows intake and technician review, Chromium signing, gateway, report correction, denial and full populated restore | 0 |
| final15 unfiltered HTTPS --lab002 | 10 passed, 4 warnings in 200.37 s. Both Windows role sessions, signed ingestion, browser V1/V2 and populated restore. No emulator in this repeat | 0 |
| --backend-integration -k test_policy_roundtrip | Original comparison failed. Reparse check and changed-predicate rejection passed, 1 passed and 24 deselected in 28.26 s | 1 then 0 |
| lab-gateway tests/test_gateway002.py | 6 passed in 1.44 s. Synthetic protocol and queue tests only | 0 |

```powershell
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
python -u backend-nest/test/run_parity.py --backend-integration
$env:PYTEST_ADDOPTS='-rs'
$env:PYTHONUNBUFFERED='1'
$testList=@('SECURITY001','CLINICAL004','CLINICAL005','GATEWAY002','ANDROID006','branch-review','android002','vault002','auth004')
foreach($suite in $testList){
 $arg="--$suite"
 $flag="AAROGEN_${suite}_ONLY"
 if($suite -cmatch '^[A-Z]+\d+$'){
   $arg='--lab002'
   [Environment]::SetEnvironmentVariable($flag,'1','Process')
 }
 Write-Output "BEGIN $suite"
 python -u backend-nest/test/run_parity.py $arg
 Write-Output "END $suite exit $LASTEXITCODE"
 [Environment]::SetEnvironmentVariable($flag,$null,'Process')
}
```

### Unfiltered HTTPS run

```powershell
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```

### Android coordinated acceptance

```powershell
$env:GRADLE_OPTS='-Dorg.gradle.jvmargs=-Xmx1536m -Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```

This command includes the full LAB-002 suite. The emulator started in 44.411 seconds on resume. This is an OS boot measurement. No app startup measurement is inferred from it. The AVD uses the existing AAROGEN_TEST_ONLY_API30 on port 5556. See the [scenario ledger](AAROGEN_BACKEND_INTEGRATION_001_FIX_E2E_REPORT.md) for outcomes and actual UI boundaries.

## Client, build and static checks

| Operation | Outcome | Exit |
| --- | --- | --- |
| Flutter analyze --no-pub | No issues reported | 0 |
| Flutter test --no-pub | 81 passed, 2 skipped as the ANDROID-001 and ANDROID-002 live runners were not present in the offline unit run. Both contracts passed in --android002 | 0 |
| Rust test and Clippy | 8 tests passed. Clippy denied warnings and passed | 0 |
| Desktop npm test | Initially 4 passed, 1 failed on old version 0.3.0 assertion. Corrected expected 0.3.1 with CSP checks retained. Repeat 5 passed | 1 then 0 |
| Tauri debug NSIS build | Installer and EXE preserved and installed for the acceptance run | 0 |
| Nest npm run build | Prisma and TS build on Windows | 0 |
| Vite typecheck, lint, build | Passed individually | 0 each |
| First Vite test | 65 passed, 1 QR image wait expired in a 482.93 s run. Kept real QR validation and waited up to five seconds for the asynchronous image | 1 |
| Vite serial rerun | 16 files, all 66 passed in 974.75 s with the revised QR wait | 0 |
| Next tsc, lint and build | All passed. Separate .next-bifix output and one build CPU | 0 each |
| Source export unit suite | 3 tests passed | 0 |
| Ruff 0.15.1 | Initial security-rule findings included a migration subprocess call (S603), two exception paths (S110) and the pre-existing unsafe-default sentinel (S105). Applied scoped fixes and reran the exact security check below successfully | 1 then 0 |

```powershell
python scripts/test_export_clean_source.py
Write-Output "END source exit $LASTEXITCODE"
ruff.exe check --no-cache --select S --output-format concise backend/app/integration.py backend/app/integration_worker.py backend/app/integration_migrate.py backend/app/core/config.py backend/app/core/rate_limit.py lab-gateway/aarogen_gateway
Write-Output "END Ruff exit $LASTEXITCODE"
Set-Location lab-gateway
python -m pytest -q tests/test_gateway002.py --tb=short --basetemp "$env:TEMP\bifix-worker-$([guid]::NewGuid())" -p no:cacheprovider
Write-Output "END queue exit $LASTEXITCODE"
Set-Location ../apps/android
dart.bat format integration_test/integration_booking_test.dart integration_test/lab005_live.dart
flutter.bat analyze --no-pub
Write-Output "END analyzer exit $LASTEXITCODE"
flutter.bat test --no-pub --concurrency=1 --reporter expanded
Write-Output "END flutter exit $LASTEXITCODE"
```

Start a new terminal at the project root with the same environment for each of these blocks.

```powershell
Set-Location apps/desktop/src-tauri
rustfmt.exe --edition 2021 src/api.rs
if($LASTEXITCODE){exit $LASTEXITCODE}
cargo.exe test --locked --offline --features custom-protocol
if($LASTEXITCODE){exit $LASTEXITCODE}
cargo.exe clippy --locked --offline --features custom-protocol --all-targets -- -D warnings
if($LASTEXITCODE){exit $LASTEXITCODE}
Set-Location ..
npm.cmd test
if($LASTEXITCODE){exit $LASTEXITCODE}
npm.cmd run tauri -- build --debug --bundles nsis -- --offline
```

```powershell
$ErrorActionPreference='Continue'
function Invoke-LocalCheck([string]$name,[scriptblock]$action){
 Write-Output "BEGIN $name"
 & $action
 Write-Output "END $name exit $LASTEXITCODE"
}
Set-Location apps/desktop
Invoke-LocalCheck 'dtest' {npm.cmd test}
Invoke-LocalCheck 'dbuild' {npm.cmd run tauri -- build --debug --bundles nsis -- --offline}
Set-Location ../../backend-nest
Invoke-LocalCheck 'nest' {npm.cmd run build}
Set-Location ../frontend-vite
Invoke-LocalCheck 'type' {npm.cmd run typecheck}
Invoke-LocalCheck 'lint' {npm.cmd run lint}
Invoke-LocalCheck 'vite' {npm.cmd run build}
Invoke-LocalCheck 'vitest' {npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000}
Set-Location ../frontend
$env:NEXT_TELEMETRY_DISABLED='1'
Invoke-LocalCheck 'next-type' {npx.cmd --no-install tsc --noEmit}
Invoke-LocalCheck 'next-lint' {npm.cmd run lint}
$env:NEXT_DIST_DIR='.next-bifix'
Invoke-LocalCheck 'next-build' {npm.cmd run build}
```

```powershell
Set-Location frontend-vite
npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000
```

### Scope of the security evidence

| Control | Evidence and limitations |
| --- | --- |
| Access and context | test_backend_integration_001.py checks pooled context and FORCE RLS. lab002_acceptance.py and lab002-browser.mjs exercise missing factor, different patient, branch and laboratory and consent revocation. Revoked permissions and sessions are covered by android006_acceptance.py |
| Signed data and replay | clinical005_acceptance.py covers versions and supersession. gateway002_acceptance.py checks altered body, incorrect scope, invalid and retired credentials, oversized input, replay and quarantine. The virtual V1 print submission failed after V2 in HTTPS4 |
| Internal isolation | integration_fix.py and integration_stage.py test wrong mounts, internal worker aliases, rejected host, least privilege and 429. An alias denial alone does not prove all service networking boundaries |
| Configuration | Production factory path enumeration, bad profile tests and secure cookie path checks. The synthetic main/branch/PHR surface never becomes a production fallback |
| Worker | A synthetic job was leased, then made eligible for retry using a fixture timestamp. A new restricted process accepted it once. Another found no duplicate. Attempts recorded LEASE_EXPIRED then PROVIDER_ACCEPTED. The other nine notification tests exercise PostgreSQL outbox, competing workers, repeat attempts, rollback, expiry, recipient and permission changes, device revocation and reminder cancellation. No live transports |
| Scanner boundaries | Scoped local Ruff S rules, offline Clippy and ZIP source scanner. No dependency metadata upload, remote vulnerability scanner, hosted CI execution, penetration test or production security certification. Prior denied scans remain excluded. Both workflow paths use Node 24 for Nest compatibility |

No test was marked passed on the basis of configuration parsing, compilation alone or earlier project reports.

## 15 December Android and export checks

The previous archive contained 123 Android files. Byte comparison on 15 December found three modified files under integration_test and no application changes. There were no new lib or native app/src files. The new booking and staged test entrypoints belong to integration_test. The verified 0.9.2+11 debug app remains separate. No customer application version increment was necessary.

The prior mobile run built in 723.3 seconds and installed in 33.7 seconds. It was interrupted without a completed test verdict. For a lower memory footprint, build the two phases once before starting the services. The test binds its fixture and result to the private emulator cache. A completion signal requires the correct nonce, reaching the end of the selected scenario and a passing Flutter binding. The prebuilt driver verifies the installed APK digest and uses the same TLS root and pins as Nginx. It requires a new build after four hours. This target cannot substitute for a release build.

```powershell
# Use the Android settings above, in a new session before launching the parity runner.
$env:BIFIX_DEVICE_RUN=Join-Path $env:TEMP ("aarogen-device-"+[guid]::NewGuid().ToString('N'))
$env:AAROGEN_COMPACT_DEBUG='1'
python backend/tests/integration_device.py
if($LASTEXITCODE){throw "No TEST ONLY defines"}
Push-Location apps/android
flutter.bat build apk --debug --no-pub --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart
if($LASTEXITCODE){throw "Debug build failed"}
Copy-Item -LiteralPath build/app/outputs/flutter-apk/app-debug.apk -Destination "$env:BIFIX_DEVICE_RUN\device.apk"
dart.bat analyze integration_test/stage_device.dart integration_test/integration_booking_test.dart integration_test/lab002_fixture.dart integration_test/doctor004_test.dart
Pop-Location
# After the emulator name and known package checks recorded in the checkpoint
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

The first PowerShell build wrapper treated a JVM informational stderr line as terminating. Using the native exit code, Gradle completed in 61.6 s, exit 0. The short-lived debug target had SHA-256 `ddde85ab629e4a2c261db5474d2c336f4b74497075c2f428e36cc1aa712756a4`. Scoped Dart analysis reported no issues, exit 0. Python AST checks and node --check frontend/e2e/desktop002.mjs succeeded. python scripts/test_export_clean_source.py passed 3 tests. The [checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md) records exact run paths and cleanup.

### Artifact and cleanup verification

Android SDK build-tools 36.0.0 aapt dump badging and apksigner verify --verbose returned a debuggable com.aarogen.health 0.9.2, code 11, with arm64-v8a, armeabi-v7a and x86_64 on both APKs. Both verified with one signer and v2 scheme, v3 false. The JVM issued a native access warning. The temporary instrumented APK was 189,375,078 bytes. The preserved `apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk` was 189,375,318 bytes, SHA-256 `c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c`. This verified app was installed back on the designated synthetic AVD after the coordinated run. Its installed hash matched. No reverse mapping remained and the emulator was stopped. Only the temporary test runner was exercised against the disposable TLS origin. Verified application delivery to a live environment remains blocked.

The four warnings in combined15 were Python asyncio policy deprecations from backend/app/main.py and backend/app/core/database.py on Windows. Scope a future event-loop migration independently of the staging rehearsal. Final targeted git diff --check, Node syntax and Python test parsing returned 0.

### Local source handover

```powershell
$out='D:\AarogenDev\hp-local\AAROGEN-BACKEND-INTEGRATION-001-FIX-source.zip'
if(Test-Path -LiteralPath $out){throw 'Preserve previous export'}
python scripts/test_export_clean_source.py
python scripts/export_clean_source.py --out $out
python scripts/check_gateway002_export.py $out
Get-FileHash -LiteralPath $out -Algorithm SHA256
```

The final digest belongs in the adjacent checksum file and the working checkpoint after packaging. Including the archive's own hash inside it would change the digest.
