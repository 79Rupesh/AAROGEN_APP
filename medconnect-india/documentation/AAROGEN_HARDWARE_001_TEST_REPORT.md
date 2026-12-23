# HARDWARE-001 · Test report

21 December 2026 · Local synthetic evidence only. Production BLOCKED.

## Environment and reproduction

PowerShell in `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india`. Start a fresh shell per group, use `. .\scripts\Use-AarogenDev.ps1`, set TEMP, TMP and TMPDIR to `D:\AarogenDev\hp-local\storage-001\test-databases`, PYTHONDONTWRITEBYTECODE and PYTHONUTF8 to 1. Private output logs are named `D:\AarogenDev\hp-local\logs\hw01-<tag>.log` and excluded from all deliverables. The runners create disposable PostgreSQL databases with generated credentials. No existing database was upgraded. The local storage profile directs caches, Rust targets and temporary outputs to D.

In the tables, P expands to `python -u backend-nest/test/run_parity.py`. An environment setting before P applies only to that run. Each result below records the command's exit status. Suites overlap and are not summed.

| Run | Command | Observation | Exit |
|---|---|---|---|
| basegateway | lab-gateway · `python -m pytest -q -p no:cacheprovider` | 6 passed before modifications | 0 |
| baseline | AAROGEN_GATEWAY002_ONLY=1 P --lab002 | 3 passed on 0034 | 0 |
| baseintegration | P --backend-integration | 68 passed, 1 skipped | 0 |
| queue1 | lab-gateway · `python -m pytest -q -s --tb=short -p no:cacheprovider` | 14 passed including Windows DPAPI | 0 |
| gate1, gate2 | AAROGEN_GATEWAY002_ONLY=1 P --lab002 | 5 then 6 passed as cases were added. Upgraded to 0035, downgraded to 0028_android_006 and upgraded again | 0 each |
| admin | `python -u backend/tests/run_admin001_chromium.py` | Admin Chromium runner passed | 0 |
| reg1 | P --backend-integration | 68 passed, 1 skipped. Includes finance, admin, integrity, provider contracts and recovery | 0 |
| regauth | P --auth004 | Historical schema 0019 ran 215 passing tests, 46 skipped. Clinical diagnostic passed, NestJS 32/32 | 0 |
| dtest, dts | apps/desktop · `npm.cmd test` and `npm.cmd run build` | 5 passed, TypeScript and Vite built | 0 each |
| drust | apps/desktop · `cargo test --offline --locked --manifest-path src-tauri/Cargo.toml` | 10 passed | 0 |
| dlint | apps/desktop · `cargo clippy --offline --locked --manifest-path src-tauri/Cargo.toml -- -D warnings` | Passed | 0 |
| dbuild | apps/desktop · `npm.cmd run tauri -- build --debug --bundles nsis --no-sign` | 0.4.7 built offline with CARGO_NET_OFFLINE and npm_config_offline true | 0 |
| Install | `AAROGEN-HARDWARE-001-DESKTOP-setup.exe /S /D=D:\AarogenDev\hp-local\na01-test-install` | Current user registration and file version 0.4.7. Previous installed EXE and uninstaller copied and compared under artifacts\0.4.6\installed | 0 |
| fpub, fana, ftest | Android mirror · `flutter.bat pub get --offline --enforce-lockfile`, `flutter.bat analyze --no-pub`, `flutter.bat test --no-pub --reporter expanded --concurrency=1` | Lockfile resolved, no analyzer issues, 85 passed, 2 runner-specific skips | 0 each |

Both backend integration runs skipped the authenticated redis-server subprocess case in `backend/tests/integration_redis.py` because the local binary was unavailable. The historical AUTH-004 runner intentionally targets 0019 and skips fixtures requiring later migrations including MFA, clinical, finance, admin and integrity. It does not give 0035 coverage by itself. The two Flutter skips require disposable ANDROID-001 and ANDROID-002 contracts. No skip counts as acceptance.

## Controlled delivery measurements

`lab-gateway/tests/test_hardware001.py::test_reliability` used 32 deterministic TEST ONLY messages, one local repeat each, four threads and a signed in-process response stub. Mean enqueue plus duplicate pair took 19.12 ms. All 32 simulated first replies were lost after the stub recorded the digest. Outstanding depth remained 32. Reopening the queue and retrying produced 32 verified duplicate acknowledgments with 32 distinct digests. The two delivery passes took 1,156.48 ms total. Traced Python heap peaked at 107,850 bytes in this interval. SQLite main file growth was 32,768 bytes. These measurements exclude OS buffers, full process RSS, external networking, database server cost and print hardware. They establish no throughput target or commercial capacity.

Worker limits are 3 seconds to connect and 8 seconds per HTTP timeout phase, 60-second delivery lease and eight automatic attempts. Retries back off exponentially. HELD needs deliberate retry, BLOCKED needs authorization follow-up. INVALID frames remain local with a bounded error code. Cleanup applies to acknowledged entries and the rolling log, never unresolved source frames. The standard queue capacity is 256 unresolved operations. The monitor displays the last authenticated pending count, which can include the submitted frame.

## Additional checks

| Run | Command | Observation | Exit |
|---|---|---|---|
| regvault | P --vault002 | 98 passed including vault, PHR, cryptography and RLS coverage | 0 |
| gate3, gate4 | AAROGEN_GATEWAY002_ONLY=1 P --lab002 | First 5 passed and 1 test assertion failed. Actual four duplicates included the two added fresh-process replays. Corrected expected count and verified 6/6 | 1, 0 |
| mfa | AAROGEN_SECURITY001_ONLY=1 P --lab002 | 8 passed at 0035 | 0 |
| acct | AAROGEN_TEST_ANDROID_ROOT=$mobile P --android002 | 30 backend and both live Flutter contract tests passed, covering both unit-run skips | 0 |
| CLINICAL004, CLINICAL005 | AAROGEN_CLINICAL004_ONLY=1 P --lab002, then AAROGEN_CLINICAL005_ONLY=1 P --lab002 | 1 and 3 passed respectively, including correction and recall | 0 each |
| ANDROID006 | AAROGEN_ANDROID006_ONLY=1 P --lab002 | 6 passed and 4 failed because dispatch tried to SELECT users as the restricted worker. See 0036 rerun | 1 |
| lab | P --lab002 | 10 passed including Chromium, doctor consent, branch restrictions, bench review and QC | 0 |
| preflight, staging, sec | ENVIRONMENT=testing, `python scripts/staging_preflight.py --allow-testing`, `python backend/tests/run_staging001_acceptance.py`, `ruff check --no-cache --select S backend/app lab-gateway/aarogen_gateway` | Single head 0035, workflow, security, recovery, restore and static checks passed. Four ledger entries, zero unbalanced | 0 each |
| gui | AAROGEN_DESKTOP001_ONLY=1 NATIVE_ACCEPTANCE_001=1 BIFIX_HTTPS=1 PYTEST_ADDOPTS="-s -rs" P --lab002 | 3 passed. Actual installed current-user application, authorized and denied operations, authentication, offline and revocation, browser/Windows synthetic payment and refund. AAROGEN_DESKTOP_TEST_EXE set to the installed path below | 0 |
| vts, vlint, vtest, vbuild | frontend-vite · `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000`, `npm.cmd run build -- --outDir "$aarogenProfileRoot\hardware-001-vite"` | 69 tests passed, build and checks passed | 0 each |
| nts, nlint | frontend · `node node_modules/typescript/bin/tsc --noEmit --incremental false`, `npm.cmd run lint` | Type and lint checks passed. No Next.js production deployment | 0 each |

## Artifacts

Directory `D:\AarogenDev\hp-local\artifacts`. All files are TEST ONLY. Windows builds are unsigned. Hashes are SHA-256.

| File | Bytes | Digest |
|---|---:|---|
| AAROGEN-HARDWARE-001-GATEWAY-TEST-ONLY.pyz | 22,827 | `2D904857E18C527882FD2BD8CF23EF06BE4D4F934286264D20750D4E8EE82DF7` |
| AAROGEN-HARDWARE-001-DESKTOP.exe | 18,053,632 | `093F0EE3BEAF5414DC79AC73ECAD000A8F882FBD7D68F956B21C7E919BD7A555` |
| AAROGEN-HARDWARE-001-DESKTOP-setup.exe | 4,376,830 | `15074E4BCE2974DA39702C234FD49CFAF2DBEFA62FB2F030A1A4542C33316294` |
| Installed D:\AarogenDev\hp-local\na01-test-install\aarogen-desktop.exe | 18,053,632 | `41EBF724EEABC7E735F4C7856D085136AD0B01A6880924B9246D174D6E7953C6` |

The two Windows EXEs differ in exactly three .rdata bytes at file offset 13755424 (UNK to NSS installer marker). The .text section was unchanged. A separate `Get-FileHash` check was used for each. Package generation used `python scripts/package_gateway002.py $pkg` and `python $pkg --profile $p` once per profile in the compatibility register, all exit 0 on Python 3.14.6. ZIP CRC, seven entries, packaged source equality and high-confidence credential pattern checks passed. The zipapp is an offline fixture generator with the gateway sources and dependency lock, without bundled site packages or provisioned identities.

## Android driver

No Android app source change or distributable Android release. The old mirror differed in two FCM files. The new mirror `$mobile` is `D:\AarogenDev\hp-local\storage-001\hardware-001\apps\android`, copied and compared to current app, tests and build inputs. With BIFIX_DEVICE_RUN set to a fresh dedicated aarogen-device directory beneath TEMP, run `python backend/tests/integration_device.py`, then in the mirror `flutter.bat build apk --debug --no-pub --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart` with AAROGEN_COMPACT_DEBUG=1 and JAVA_TOOL_OPTIONS=-XX:ActiveProcessorCount=2. Both exited 0. Keep driver, local trust and ephemeral provisioning outside the source export.

The copied device.apk was 104,633,150 bytes with SHA-256 `39CF2924C4A4B7A885EA4C1B97054C7D02CD90D4767CD9898AEA5CEAF0C78B3C`. Build Tools 36.0.0 `aapt dump badging` reported com.aarogen.health 0.10.5+17, native entries arm64-v8a, armeabi-v7a and x86_64. Only x64 emulator execution was targeted. The first truncated PowerShell output pipeline reported failure. Capturing the complete `apksigner.bat verify --verbose` output returned 0 and v2 verification passed.

## Negative acceptance and integrity

| Expected defense | Observed synthetic evidence |
|---|---|
| Refuse wrong lab, wrong branch and unauthorized gateway | Altered route, changed body and stale request returned 401. Staff outside scope received 403. Machine headers did not grant bench or monitor access. Restricted role saw zero frames without the right context. |
| Refuse expired, replaced and revoked credentials | 401 including a revoked credential with a future expiry. Retired fingerprint reuse returned 409. Revoking the analyzer binding removed the active association. |
| Refuse unknown sample, order mismatch, device mismatch and invalid input | SAMPLE_OR_ORDER, ASSOCIATION and INVALID_FRAME quarantine observed. Oversized envelope received 413. Invalid source status never reached entry. No patient was created by ingestion. |
| Reject unsupported code, unit, stale mapping and conflicting duplicate | MAPPING, UNIT, OUT_OF_ORDER and CONFLICT recorded. A stale staged observation could not be entered, 409. A pathologist could dismiss with reason once. A technician could not dismiss, 403. |
| Avoid duplicate observations on concurrent submit and restart | Three same-frame submissions produced one STAGED and two DUPLICATE responses. Two fresh FastAPI processes replayed HL7-TEST-2. Exactly one work item and four duplicate events remained. Entering twice returned 409. |
| Reject unauthorized review or missing QC | Reception entry and worklist returned 403. Technician entry alone did not clear QC. Missing QC returned 409. LAB-002 exercised named bench, policy levels, warning decisions, timing and supersession. |
| Reject unauthorized or invalid signatures | CLINICAL-005 refused wrong signatures with 400 and rejected unauthorized changes. The released version's ciphertext, nonce, capsule, digest and signature remained unchanged. Corrected notifications asserted. Native IPC exposes a browser-workstation requirement. |
| Reject expired authority and withdrawn printing | CLINICAL-005 returned 409 for withdrawn documents and rejected pending stale submissions. Wrong actor could not finish a preview. Clinical print proof discloses identity and digest only. |
| Reject fake receipts and repeat labels | Before payment the workflow exposed no receipt or refund references. Spoofed requests returned 404. Wrong printer, arbitrary reference, too many copies and missing confirmation returned 422. Repeat initial submission failed. Confirmed reprint matched the first digest. Requests, cancellation, failure and virtual success appeared in audit. |
| Deny revoked consent | LAB-002 Chromium and doctor session cases passed authorized access and revocation checks. QR lookup is subject to session and consent. No access token is encoded on a sample label. |

Relevant sources are `backend/tests/gateway002_acceptance.py`, `lab002_acceptance.py`, `clinical005_acceptance.py`, `android006_acceptance.py`, `frontend/e2e/lab002-browser.mjs`, `desktop002.mjs` and the two gateway test files. All medical values are isolated TEST ONLY fixtures. No physical scanner decoding, print quality, vendor interoperability, clinical thresholds or external delivery is inferred.

## Final schema and connected run

The final single head is `0036_notice_dispatch`. The prior notification worker queried public.users with an unprivileged connection and used an installation ID as though it were a user. The added function checks a single current lease and the existing resource eligibility rules. No client or worker received SELECT on the users table as a fix.

| Run | Command | Observation | Exit |
|---|---|---|---|
| notice | AAROGEN_ANDROID006_ONLY=1 P --lab002 | 11 passed, including deactivation between claim and dispatch, mismatched identifiers, worker privileges, expiry and restart. A log sharing error prevented the wrapper from appending its final summary. The pytest count and process exit were captured separately | 0 |
| gate5 | AAROGEN_GATEWAY002_ONLY=1 P --lab002 | 6 passed after 0036 → 0028 → 0036. Runtime role and gateway RLS tested | 0 |
| regnew | P --backend-integration | 67 passed, 1 failed, 1 redis-server skip. A provider mock returned a job dictionary where a boolean authorization was required. The service refused dispatch. The test now models all three database responses and checks denied, missing and non-boolean authorization never invokes transport | 1 |
| pre2, sta2, sec2 | Repeat preflight, staging and sec commands above at 0036 | Strict YAML and head passed. Staging workflow, security, recovery and restore passed. Backup 0.44 s, restore 2.83 s, four ledger entries and zero unbalanced. Static checks passed | 0 each |
| combo1 | Environment below and P --lab002 | 1 connected scenario passed in 526.95 s. The 9 other LAB-002 scenarios were deselected by -k chromium. The full LAB-002 run above includes all ten | 0 |

### Connected lifecycle

Only AAROGEN_TEST_ONLY_API30 on emulator-5556 was used. The package was absent before the run. `adb -s emulator-5556 install --no-streaming -r "$env:BIFIX_DEVICE_RUN\device.apk"` succeeded and the installed SHA-256 matched. No physical Android claim. The runner used a fresh TEST ONLY root, pinned HTTPS at loopback, synthetic session factors and the installed 0.4.7 binary. Existing controls stayed enabled including the 61-second booking quota wait.

```powershell
$env:AAROGEN_DESKTOP_TEST_EXE="D:\AarogenDev\hp-local\na01-test-install\aarogen-desktop.exe"
$env:BIFIX_HTTPS='1'
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:NATIVE_ACCEPTANCE_001='1'
$env:NATIVE_PAYMENT_FAILURES='1'
$env:AAROGEN_TEST_ANDROID_ROOT=$mobile
python -u backend-nest/test/run_parity.py --lab002
```

1. The disposable fixture created a synthetic patient with permanent Health ID. Android reserved a booking. Windows matched that booking, checked in the patient and created the order, sample and invoice. Account registration UI was outside this particular run.
2. Android demonstrated failed and pending payments with no posting, then reconciled a lost capture response to one payment. Separate reviewers completed a synthetic refund. Chromium and Windows confirmed the transaction history. The receipt and refund were checked against the same branch, patient and invoice. Journal balance and 9,050 net minor units were checked before and after restore.
3. Windows resolved the simulated patient card. The virtual label reference matched the scanned sample. The booking, invoice, receipt, label and refund finished VIRTUAL while the alternate barcode proof was cancelled. Duplicate Enter, invalid sample, long paste and focus restoration were exercised.
4. The existing gateway delivered a signed HL7-TEST-2 message from encrypted storage. One duplicate and one unknown-sample quarantine were observed. Only one assignment was staged. The technician viewed provenance, accepted the entry and reviewed with the synthetic QC run. Independent negative cases in gate5 establish missing-QC refusal.
5. The authorized browser signed and released the encrypted report. Patient and doctor PDF access, signature verification, consent revocation with 403 and separately approved access were checked. Android rendered V1 and requested correction. Browser review and signing issued V2, preserving V1 and invalidating the stale print job. Android completed corrected history and notification checks.
6. The second disposable database restored the captured snapshot. Row digests, audit and notice evidence, gateway tables, grants, RLS and both Ed25519 signatures matched. Android phase durations were 34,215 ms for booking, 22,090 for pending, 21,536 for recovery, 149,880 for review and 17,180 for the receipt. These include test waits. After verifying the temporary driver hash, its test package was removed and absence checked. The dedicated emulator was shut down.

The clinical browser, signing workstation and patient/doctor actions are synthetic test actors. No real report, external payment or notification was issued.

## Final reruns and source delivery

| Run | Command | Observation | Exit |
|---|---|---|---|
| regfinal | P --backend-integration | 68 passed, one authenticated Redis test skipped for the missing local redis-server executable. The malformed-reply test now proves authorized submission and explicit denial before transport | 0 |
| gate6 | AAROGEN_GATEWAY002_ONLY=1 P --lab002 | 8 passed at 0036 after the worklist check. Added expired and missing session card denials, plus staged sample rejection, blocked old barcode, denied entry and print, no inherited observation and retained original slot | 0 |
| finalsec | `ruff check --no-cache --select S backend/app lab-gateway/aarogen_gateway` | Static rules passed. No general security guarantee | 0 |

The full Android-linked scenario preceded the final stale sample display guard. The guard adds only a filtering step before worklist display. Its positive and rejection paths were separately exercised by gate6. Android application code was unchanged.

The final fullgw run used the same installed EXE, BIFIX_HTTPS=1, AAROGEN_GATEWAY002_LIVE=1, AAROGEN_CLINICAL005_BROWSER=1 and PYTEST_ADDOPTS="-s -rs" with P --lab002 on 0036. All 10 passed in 190.06 seconds, exit 0. This time the browser created the booking. The installed Windows monitor and assigned entry, signature and V2 browser workflow and database restore ran with the final worklist guard.

The source export uses `python scripts/test_export_clean_source.py` (three exclusion tests passed, exit 0), `python scripts/export_clean_source.py --out $out` and `python scripts/check_gateway002_export.py $out`, with `$out` set to `D:\AarogenDev\hp-local\AAROGEN-HARDWARE-001-source.zip`. Check CRC, safe member names, credential patterns, generated-file exclusions and byte equality of the changed application, tests, migrations and six handover files. The final SHA-256 and archive results are recorded outside the archive to avoid a self-referential digest. All eight documented NTFS junctions matched their expected targets.
