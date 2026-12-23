# NATIVE-ACCEPTANCE-001 test report

19–20 December 2026 · Local synthetic fixtures only

## Scope and reproduction

Use PowerShell at `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india`. No new migration. The database runs used disposable PostgreSQL 18.4 clusters. Migration and runtime users are separate. The only tested providers are local stubs. Log identifiers below refer to private `D:\AarogenDev\hp-local\logs\na01-<id>.log` files. Use individual command outcomes in multi-command jobs. A zero shell result can hide a skipped test or an earlier failure.

```powershell
. .\scripts\Use-AarogenDev.ps1
$env:TEMP=$env:TMP=$env:TMPDIR="$aarogenProfileRoot\test-databases"
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
$mobile="$aarogenProfileRoot\native-acceptance-001"
$localRoot='D:\AarogenDev\hp-local'
$env:AAROGEN_DESKTOP_TEST_EXE="$localRoot\na01-test-install\aarogen-desktop.exe"
```

Start each independent profile in a clean shell. In the table `P` means `python backend-nest/test/run_parity.py`. A selector with value 1 means a process-scoped environment variable.

## Backend and portals

| Profile or command | Observed result | Exit |
|---|---|---|
| P --backend-integration · gate | 56 passed, 7 skipped. An invalid trigger lookup hid six critical checks. Rejected as entry evidence. | 0 |
| P --backend-integration · core1 with PYTEST_ADDOPTS=-k test_core_integrity_0034 | 7 passed, 56 deselected. The corrected trigger check now fails on a missing latest schema. | 0 |
| P --backend-integration · reg1 | 62 passed, one live Redis case skipped. Includes FINANCE-001, ADMIN-001, 0034, HTTPS edge, Nest, web and isolation. | 0 |
| P --auth004 · reg2 | 205 passed, 46 skipped in the historical schema run. One independent diagnostic passed. Nest parity passed 32. | 0 |
| P --vault002 · reg2 | 98 passed. | 0 |
| P --lab002 · reg2 | Separate runs with AAROGEN_CLINICAL004_ONLY, AAROGEN_CLINICAL005_ONLY, AAROGEN_GATEWAY002_ONLY and AAROGEN_ANDROID006_ONLY. Respectively 1, 3, 3 and 10 passed. | 0 each |
| python backend/tests/run_production001_workload_and_e2e.py · reg1 | Local synthetic finance, metrics and restore passed. Backup 0.51 s and replay 3.20 s, 6 ledger rows, 1 refund, 12 audits, 0 unbalanced journals, 1 resolved settlement. | 0 |
| python backend/tests/run_admin001_chromium.py · reg1 | Initial lab, doctor, support and privacy operations and committed state passed. Extended checks below supersede this subset. | 0 |
| lab-gateway · python -m pytest -q -p no:cacheprovider | 6 passed. | 0 |
| frontend · npm.cmd run lint and node node_modules/typescript/bin/tsc --noEmit --incremental false | Next.js lint and TypeScript passed. No claim of full Next.js page coverage. | 0 each |
| frontend-vite · npm.cmd run typecheck, npm.cmd run lint, npm.cmd run build -- --outDir "$aarogenProfileRoot\na01-vite-output20" · web20 | Typecheck, lint and build passed. | 0 each |
| frontend-vite · npm.cmd test -- --maxWorkers=1 --no-file-parallelism · web20 | 68 passed. Doctor form exceeded Vitest's 5 s timeout under load. | 1 |
| frontend-vite · npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000 · vit20 | All 69 passed across 17 files. The same doctor form completed in 2.145 s. | 0 |
| P --lab002 · web20 | Full LAB-002 rerun including Chromium. 10 passed, 4 warnings in 326.24 s. | 0 |
| python -u backend/tests/run_admin001_chromium.py · adm20 | Patient denial, lab and site decisions, doctor, support, privacy, suspension and reinstatement, session revocation, self-grant rejection, grant and revoke, finance, audit and health. Checked database state, restored audit equality, denied actor, branch reviewer and site verification. | 0 |

AUTH-004 runs against a historical schema and test role. Later migrations for MFA, clinical, finance, admin and integrity are not all present. The default summary did not attribute each of the 46 skips. Separate current-head runs provide the evidence for later features. The integration Redis skip is explicit at `backend/tests/integration_redis.py:105` because the local server binary was unavailable.

The first expanded Admin browser run checked an incorrect branch activation expectation. Site verification leaves activation separate. A subsequent run sampled the redirect too early. The final harness waits for the route and the actual login response before supplying a fresh synthetic MFA proof over a private pipe. Admin MFA was submitted via the browser request context. The successful run compares audit rows and actor identity after pg_restore in the isolated cluster.

## Flutter and Windows

The D drive Flutter mirror matched 48 lib, 23 test, 9 integration and 27 Android application source files plus package and Gradle metadata. Generated registrants are excluded. Use `AAROGEN_COMPACT_DEBUG=1`. The Python TLS test helper was also staged in the matching relative location.

| Working directory and command | Result | Exit |
|---|---|---|
| Android · flutter.bat test --no-pub test/finance001_test.dart | Delayed receipt reproduced prior-account exposure before the fix. Both tests passed after the fix. | 1 then 0 |
| Android · flutter.bat test --no-pub --reporter expanded --concurrency=1 · device20 | 83 passed. The two opt-in tests require the ANDROID-001 and ANDROID-002 disposable servers and passed separately. Previous missing TLS fixture in the external copy corrected. | 0 |
| Android · flutter.bat analyze --no-pub · device20 | No issues before doctor selector update. | 0 |
| Android · flutter.bat build apk --debug --no-pub and same with --split-per-abi | Universal and three ABI files inspected separately. | 0 each |
| apps/desktop · npm.cmd test and npm.cmd run build · desk45b | 5 tests passed and bundle built. The earlier version assertion was updated from 0.4.4. | 0 each |
| apps/desktop · cargo test --offline --locked --manifest-path src-tauri/Cargo.toml | 10 tests passed on 0.4.5 including both settlement batch states and malformed response rejection. | 0 |
| apps/desktop · cargo clippy --offline --locked --manifest-path src-tauri/Cargo.toml -- -D warnings | Passed. | 0 |
| apps/desktop · npm.cmd run tauri -- build --debug --bundles nsis --no-sign | 0.4.4 and 0.4.5 packaged. The release boundary continues to disallow these test origins. | 0 each |

## Installed UI runs

Use `python -u backend-nest/test/run_parity.py --lab002` with the profile above. The installed executable was hash-checked before GUI automation. The controller attaches to the installed WebView2 process on a loopback CDP port. Browser steps run separately in Chromium.

| Evidence | Added environment and observations | Exit |
|---|---|---|
| six4 | BIFIX_HTTPS=1, AAROGEN_DESKTOP002_LIVE=1, AAROGEN_CLINICAL005_BROWSER=1, PYTEST_ADDOPTS="-s -rs -k chromium". 0.4.4 installed six-role run passed in 188.87 s, 1 selected and 9 deselected. Scope denial, custody, duplicate scan, review and workstation restriction. Chromium signed V1 and corrected V2, decrypted the patient PDF and independently checked the doctor capsule. | 0 |
| fin20 | BIFIX_HTTPS=1, NATIVE_ACCEPTANCE_001=1, AAROGEN_DESKTOP001_ONLY=1, AAROGEN_CLINICAL005_BROWSER=1, PYTEST_ADDOPTS="-s -rs -k native_financial_controls". Checkout, receipt and three roles reached discrepancy resolution. The Rust response projection expected an absent field. | 1 |
| fin45 | Same profile on 0.4.5. Chromium failed payment and pending reload through capture. Installed WebView invoice search, receipt, refund request, review, approval, summary, ledger, settlement import and resolution. SQL checked three independent actors, balanced journals and closed discrepancy. 1 passed, 2 deselected in 257.41 s. | 0 |
| winStable | AAROGEN_DESKTOP001_ONLY=1, PYTEST_ADDOPTS="-s -rs". On 0.4.5 the contract and installed GUI passed, 2 passed in 57.02 s. One dedicated HTTPS case skipped here and run separately in fin45. Includes suspension, account switching, denied scope, session revocation, offline state and privacy. | 0 |

## Android and linked workflow

Prepare a new private, absent `aarogen-device-<32 lowercase hex>` child of TEMP for `BIFIX_DEVICE_RUN`. Run `python backend/tests/integration_device.py` to issue short-lived test-only loopback trust. Set `JAVA_TOOL_OPTIONS=-XX:ActiveProcessorCount=2`. From the Android staging copy run the following.

```powershell
flutter.bat build apk --debug --no-pub --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart
```

Copy app-debug.apk to device.apk inside that same directory and check its digest. Use only the dedicated `AAROGEN_TEST_ONLY_API30` emulator on emulator-5556. After verifying any existing package is a known test build, install via `adb -s emulator-5556 install --no-streaming -r "$env:BIFIX_DEVICE_RUN\device.apk"`. Compare device and local SHA-256. Run at the repo root.

```powershell
$env:BIFIX_HTTPS='1'
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:NATIVE_ACCEPTANCE_001='1'
$env:AAROGEN_ANDROID_TEST_EMULATOR='emulator-5556'
$env:NATIVE_ANDROID_SIGNUP='1'
$env:AAROGEN_TEST_ANDROID_ROOT=$mobile
python -u backend-nest/test/run_parity.py --lab002
```

The host live contract and account tests run first. The emulator receives mock messages in private app storage. The registration fixture binds to loopback and accepts the emulator alias on that service only. The subsequent driver uses the pinned HTTPS endpoint at 127.0.0.1 port 18443. Production hosts and authentication checks are unchanged.

The first registration run (combo20) exited 1 with a host validation error. The restricted local alias fixed it. In combo21 the two opt-in host tests passed. The actual four-test emulator suite passed in 27 s including a storage round trip, welcome, English and Hindi controls, registration, synthetic OTP, Health ID recovery, password reset, restart and rejection after refresh replay. The active phone-verified account joined to exactly one patient with a permanent ID. The booking fixture reuses those database IDs and compares the Health ID. Consent and staff grants are separate setup steps.

Combo21 passed Android reservation, Windows intake, interrupted payment, branch review, independent browser refund approval, verified web receipt, virtual printing, signed gateway delivery, duplicate quarantine and technical review. The doctor selector waited for an old seed name and failed, exit 1. Combo22 rebuilt the integration driver with a fresh certificate. It checks the authorized consent, permanent Health ID and uniqueness of the listed name. The run was interrupted during the account build. Combo23 reused this verified driver.

## Connected run with registered identity · combo23

The four Android account tests passed again. The same user and permanent ID progressed through reserve, Windows intake, pending double-tap, process stop, recovery, verified receipt, refund, independent approval, gateway delivery and technical review. The local Chromium workstation released the report. Android confirmed doctor consent, draft and final consultation, prescription, appointment, sample history, PDF rendering, denial after revocation and both logouts. The correction preserved V1 and invalidated a stale V1 print job. Authorized Android recipients saw V2. The database join returned 9,050 minor units, distinct refund actors and balanced journals.

Exit 1 occurred on the last Android receipt display. The controller chose the first Receipt button after a staff test added another paid invoice. It did not find the expected net amount. The next driver locates the exact original order in the invoice title and the completed refund history. This run did not reach linked database replay.

## Admin stale decisions and Android retry

`python -u backend/tests/run_admin001_chromium.py` in adm24 exited 0. A signed-in patient submitted a validly formed branch decision through the browser request context with CSRF and received 403. Two real tabs opened the pending application. The first approved it, the second received 409. The current administrator's attempt to suspend themselves received 403 and their active flag was unchanged. Verified the earlier actions and the separately restored audit again.

Combo24 introduced driver SHA-256 `077CFF68395A09042DFFAECEDD7275174DA7EBC8DCB71A7BCB7699060535A730`. It exited 1 during an account recovery assertion before the later driver could run. The PHR prerequisite refused the unexpected installed package. For combo25 the Android account driver waits up to 80 pumps of 250 ms for the actual Health ID, with no OTP resubmission or relaxation of the assertion.

## Accepted connected run · combo25

The exact linked command above exited 0. Two host live tests, four emulator account checks and the selected Chromium case passed. The latter took 461.48 s with 9 unrelated tests deselected and 4 warnings. The previous full LAB-002 run covered all 10 cases.

1. The emulator completed enrollment, OTP, Health ID recovery, a password change and session checks. The database verified the active account, phone flag and permanent ID. One test driver handles enrollment and a second driver handles booking against the same database.
2. Android selected the assay and slot. Installed Windows 0.4.5 reception checked in the linked reference, recorded collection and created the invoice. Android double-tapped TEST ONLY payment, waited for PENDING, was force-stopped, signed in again, recovered the original order and captured once. The first receipt was 100.50 INR. Windows review and a separate Chromium approver completed the 10.00 INR patient refund. Approval happened before clinical review.
3. Windows verified a synthetic QR, previewed and submitted virtual label, invoice and receipt jobs, cancelled a barcode job, received the sample, checked duplicate handling and reviewed signed gateway simulator input. Chromium exercised scoped QC and the signing workstation. No physical hardware was involved.
4. Android opened signed reports, tested consent restrictions and verified the corrected report. Chromium checked unchanged V1, corrected V2 and rejection of an old print job. The related doctor capsule was checked independently. The patient and doctor logouts and denial after revocation passed. Consent and workstation state include fixture setup and browser request-context operations.
5. With multiple invoices, Android explicitly selected the original order and verified both its net 90.50 INR receipt and COMPLETED refund history. SQL checked the patient, lab, branch, sole posted order, three distinct actors and balanced journals before and after replay.
6. The disposable restore used a transaction snapshot, row-content hashes across the registered tables, column privileges, RLS flags and normalized policies. The restricted runtime saw no reports outside the tenant. Both database ciphertext references and V1/V2 Ed25519 signatures verified. The Admin management records are populated and independently restored by adm24. They are a separate scenario.

## Separate native document and account exercise · phr25

With the D staging root set as above, `AAROGEN_ANDROID003_FIX_EMULATOR=emulator-5556` and default scope all, `python -u backend-nest/test/run_parity.py --android003-fix` exited 0. One test passed in 463.63 s with 6 warnings. Its installed Android system-picker scenario passed in 87 s, followed by a 10 s restart scenario. The first verified synthetic PHR selection, upload, download, ownership restrictions, consent, doctor access, session recovery, first enrollment, lost-response recovery, encrypted backup and refusal to rotate the doctor key without proof. Chromium compatibility, forced process stop, session restoration and encrypted import passed. This exercise used separate synthetic accounts. The installed APK matched the staged hash `4A774DAB10D23C100DB3D11E2CD37C76D699C10D4C08563F85E0FD5C4E9F603F`.

`python scripts/test_android007_measure.py` passed 4 counter and timing tests. `python scripts/test_export_clean_source.py` passed 3 exclusion tests. Both commands exited 0.

## Runtime sampling · measure25

`adb -s emulator-5556 install --no-streaming -r <universal>` and `python -u scripts/native001_measure.py guard <universal> <uppercase SHA-256>` exited 0. Two Activity Manager timeouts recovered to the expected configuration guard. From the Android copy, `flutter.bat build apk --debug --no-pub --target-platform android-x64 --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002` built the separate interactive probe. Installed it using the same adb command. `python -u scripts/native001_measure.py welcome <probe> <uppercase SHA-256>` exited 0. Both runs compared the local hash to the installed base APK. Restored the universal TEST ONLY APK, checked its hash and stopped the named test emulator.

## App bundle · bundle25

The earlier no-pub packaging attempt used stale integration plugin metadata. Refreshed the locked dependencies on D with `flutter.bat pub get --offline --enforce-lockfile`. Flutter analysis reported no issues. With `AAROGEN_PACKAGING_TEST=1` and `AAROGEN_COMPACT_DEBUG=1`, `flutter.bat build appbundle --release` succeeded. Preparation, analysis and build each exited 0. `jarsigner.exe -verify <aab>` verified the JAR with a self-signed test signer. Checked its fingerprint with `keytool.exe -printcert -jarfile <aab>`. Ran `java.exe -cp "<aapt2-proto-9.5.0-16666295.jar>;<protobuf-java-3.25.5.jar>" scripts/Native001Bundle.java <aab> 0.10.5 17` from the repository. Package and all three ABI checks passed. The protobuf library emitted a sun.misc.Unsafe deprecation warning. The archive copy matched at 68,211,525 bytes, SHA-256 `D76AE84323780B98A1630E13EE26EAD3720E519208085E1B218305B9451EE200`. Final exit 0. No Play or physical device test.

## Installed Windows 0.4.5 · six45b

Checked the installed executable against SHA-256 `C303D55E3C54E6D9628FC5FF831CC76CFB596BDB24A8ABF7C87EA20EC4390896`. With the same environment and selector as six4, `python -u backend-nest/test/run_parity.py --lab002` completed one linked six-role test in 201.23 s, 9 deselected and 4 warnings, exit 0. The first attempt six45 reached HTTP 429 during repeated logins. The Chromium exchange test in `frontend/e2e/lab002-browser.mjs` now spaces sign-ins by five seconds. Server throttling and MFA requirements remain unchanged. The installed version covers owner, receptionist, phlebotomist, technician, pathologist and branch administrator. Workstation signing remains independent.

## Protected administrators and audit replay · adm26, adm27, reg27

Ran `python -u backend/tests/run_admin001_chromium.py` on a new disposable database for each attempt. Added a second manager with USER_MANAGEMENT alone, an independent password, TOTP factor and isolated browser context. In adm26 the three forbidden account operations returned 403 but SQL could not find their audit entries. Exit 1. The corrected server records denial before raising the same exception. No user-supplied audit reason is reflected in these denials.

In adm27, the existing approval, grants, self-protection and stale-tab checks passed again. The restricted manager's attempts to suspend the platform administrator and revoke their sessions were refused. The original administrator continued to use the live session. SQL verified three explicit denials with the correct actor, target and action, unchanged account and session, and the limited manager's sole capability. Repeated the checks on the separate pg_restore database and compared all audit rows. Exit 0.

After that change `python -u backend-nest/test/run_parity.py --backend-integration` passed 62 tests in 41.31 s with 10 warnings and one skip. Exit 0. The isolated live Redis worker test at tests/integration_redis.py:105 requires a local redis-server binary.

## Android payment failure and reply loss · fault28 and fault29

Used the pinned debug build command above with a fresh temporary TLS fixture and `flutter.bat pub get --offline --enforce-lockfile`. Both debug builds and `flutter.bat analyze --no-pub` exited 0. Each installed hash was checked. Used the linked command with `NATIVE_PAYMENT_FAILURES=1`, omitting the signup and account-emulator options. This independent scenario uses a new synthetic patient. The registered patient evidence remains combo25. Each attempt used a new PostgreSQL cluster.

- fault28 reached an explicit FAILED attempt, a new PENDING order and a process stop. Database checks found neither attempt had posted money. The UI recovered the order, lost the verification reply and showed the receipt on Retry. Automation then missed the Cancel target while editing the refund form. 1 failed, 9 deselected in 157.92 s, exit 1. The driver now clears input focus, waits for layout, centers the requested form action and requires a hit-testable target.
- In fault29 the installed app again entered FAILED and PENDING. Two taps created just one pending attempt after the failed order. After restart, the test transport consumed one real successful verification response and raised a client network error before delivery to the UI. The app's Retry read the posted state. The receipt showed 100.50 INR. The user dismissed a draft, reopened the form and requested 10 INR. SQL found exactly the original failed and captured order IDs, one posting against the recovered ID and one refund request. The installed Windows branch administrator moved the request to UNDER_REVIEW.

The test hook is confined to `apps/android/integration_test/integration_booking_test.dart` and targets only the pinned loopback verification route. It leaves the server commit, MFA and TLS intact. No simulated bank cancellation was added. The verification schema at `backend/app/api/v1/finance.py:159` has no CANCELLED outcome.

fault29 completed with 1 passed, 9 deselected, 4 warnings in 296.12 s. Exit 0. The restriction selected only the connected Chromium case. Windows intake and independent refund review, separate approval, simulated gateway, technical review, V1/V2 and final Android receipt passed. SQL on the source and restored cluster found one FAILED order without payment and one PARTIALLY_REFUNDED order with payment, 9,050 minor units net, three independent actors and balanced journals. The driver verified one completed refund on the correct order. Reinstalled and rehashed the universal TEST ONLY APK, then shut down the dedicated emulator.

## Windows security boundaries checked

- `apps/desktop/src-tauri/src/security.rs` uses per-account Windows DPAPI protection and a fresh in-memory authentication key per vault. The Rust `scoped_dpapi_roundtrip_and_tampering` test covers a successful same-account round trip, rejection with different account entropy and byte changes. No assessment across Windows installations.
- `apps/desktop/src-tauri/src/api.rs` restricts the debug connection to loopback and disables proxy and redirect handling. HTTPS accepts a designated staging root. An expired read may be retried after rotation. Writes are not replayed automatically.
- `apps/desktop/src-tauri/src/lib.rs` exposes dispatch and lock. The synthetic WebView2 driver in `frontend/e2e/desktop001.mjs` checks denied filesystem access, unsupported signing and URL parameters and rejected navigation. The regular test previously verified explicit logout, server-side session revocation, unauthorized branch and laboratory rejection and offline cleanup. No claim of an independent penetration test.

## Windows package update and timed session test

The first opt-in idle attempt (idle30 on 0.4.5) selected the email notification checkbox in settings. The immediate match at 3 ms was invalid. 1 failed, 2 deselected, exit 1. The controller now selects only a visible email input of type email in the sign-in form. A separate issue in main.tsx displayed a hardcoded 0.4.1. The badge reads package.json in 0.4.6. The installed login test compares the rendered value with this manifest.

From apps/desktop with `CARGO_NET_OFFLINE=true` and `npm_config_offline=true`, ran the following in desk46.

| Command | Result | Exit |
|---|---|---|
| npm.cmd test | 5 passed including npm and Tauri version consistency and CSP | 0 |
| cargo test --offline --locked --manifest-path src-tauri/Cargo.toml | 10 passed, 0 ignored | 0 |
| cargo clippy --offline --locked --manifest-path src-tauri/Cargo.toml -- -D warnings | Passed | 0 |
| npm.cmd run tauri -- build --debug --bundles nsis --no-sign | TypeScript, Vite, debug EXE and NSIS installer built | 0 |
| AAROGEN-NATIVE-ACCEPTANCE-001-DESKTOP-setup.exe /S /D=D:\AarogenDev\hp-local\na01-test-install | Registry and installed binary 0.4.6. Current user TEST ONLY. Prior files backed up and checked. | 0 |

Checked the size and SHA-256 of all five Android archive files, six Windows archive files and two retained installed binaries against the [artifact report](AAROGEN_NATIVE_ACCEPTANCE_001_ARTIFACTS.md). All 13 matched. Compared the npm, npm lock, Cargo, Cargo lock and Tauri metadata. All resolved to 0.4.6. The login badge on the installed app matched.

### Installed idle and role tests · idle46, idle46b

Used the installed 0.4.6 hash from the artifact report, `AAROGEN_DESKTOP001_ONLY=1`, `NATIVE_DESKTOP_IDLE=1`, `PYTEST_ADDOPTS='-s -rs -k "test_desktop or test_contracts"'` and `python -u backend-nest/test/run_parity.py --lab002`. In idle46 the contract passed, but one long Playwright selector wait timed out at 330 s. The actual session state at that point was unmeasured. 1 failed, 1 passed, 1 deselected in 360.15 s, exit 1.

In idle46b the same installed EXE ran with a validated login selector, a passive WebView clock, an input counter, independent SQL samples and host polling. No timing constant or account assurance changed. The visible session was active at 271,184 ms, with zero keyboard or pointer inputs. The actual login form appeared at 300,047 ms. The workspace, role selector and inbox were absent, password empty and the current-session IPC rejected. SQL confirmed revocation of the latest interactive session. All six workspaces, explicit logout on other accounts, suspension, revoked login, cross-scope rejection, offline privacy and the independent API contract passed. 2 passed, 1 deselected, 4 warnings in 346.69 s, exit 0. The selected-out finance case has its own HTTPS profile. The earlier timeout prevents a claim about reliable idle behavior under every host condition.

### Installed Windows 0.4.6 finance · fin46

With the installed EXE, `BIFIX_HTTPS=1`, `NATIVE_ACCEPTANCE_001=1`, `AAROGEN_DESKTOP001_ONLY=1` and `PYTEST_ADDOPTS='-s -rs -k test_native_financial_controls'`, ran `python -u backend-nest/test/run_parity.py --lab002`. Chromium exercised failed payment, recovery of a pending order after reload and a paid receipt. The installed GUI handled invoice search, refund request, review, independent approval, ledger, financial summary, settlement import and resolution. Database checks confirmed three different actors, one payment, a completed refund, balanced journals and resolved settlement. 1 passed, 2 deselected, 4 warnings in 76.64 s. Exit 0.

### Installed Windows 0.4.6 six-role retest · six46

`python -u backend-nest/test/run_parity.py --lab002` with `BIFIX_HTTPS=1`, `AAROGEN_DESKTOP002_LIVE=1`, `AAROGEN_CLINICAL005_BROWSER=1`, `PYTEST_ADDOPTS='-s -rs -k chromium'` and the verified 0.4.6 installation. 1 passed, 9 deselected, 4 warnings in 161.27 s. Exit 0. Installed WebView2 passed operations for owner, receptionist, phlebotomist and technician, then the change workflow for pathologist and branch administrator. Chromium confirmed immutable V1, independent V2 review and signing, secure patient PDF and doctor capsule. The installed software did not perform workstation signing.

### Source handover

Run `python scripts/test_export_clean_source.py`, `python scripts/export_clean_source.py --out <zip>` and `python scripts/check_gateway002_export.py <zip>` with the destination in the artifact report. The export checks include exclusions, CRC, required sources and high-confidence secret patterns. Compare each of the six reports and representative changed sources byte for byte. Write and re-read a separate SHA-256 sidecar. The final archive-specific figures and exits are recorded after export in the local development checkpoint to avoid a circular digest.
