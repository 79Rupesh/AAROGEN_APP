# PERFORMANCE-001 | Regression and evidence

**PARTIAL · TEST ONLY · 22–23 December 2026.** Only completed runs with a recorded test outcome count. The first integration and Flutter logs lack completion markers after an interruption and are excluded from pass totals. Native run data from the previous milestone is identified separately. The script stores sanitized aggregates and SHA-256 digests only. Retain raw logs privately on the test host.

## Run key

Run Python commands from medconnect-india. The parity command below means python -u backend-nest/test/run_parity.py with the indicated flag. Use scripts/Use-AarogenDev.ps1 in an isolated shell and retain the loopback-only settings from the baseline document. Restore the process environment between profiles. Run high-memory jobs sequentially.

|ID or group|Invocation and scope|
|---|---|
|before, after, alternated|--backend-integration with AAROGEN_PERFORMANCE_001 set to history or paired. Real isolated PostgreSQL and restricted app identity.|
|paced, solo, soak, quiet, renewed|Same harness with load or endurance. A normal parity exit records a completed collection including a stop. The quiet PowerShell wrapper returned 2 after collection for a 401. See [load report](AAROGEN_PERFORMANCE_001_LOAD_TEST.md).|
|money, edge, micro|Finance and edge modes plus python scripts/performance001_components.py. No external services.|
|buildBefore, buildAfter, buildPhr, buildLab|Compiled Vite build with new output directories on D and applicable modes.|
|package and zip|The first PowerShell wrapper substituted the job name for the variant directory. Those three calls failed before packaging. The zip runs supply distinct source variants to scripts/release001_web.py and check CRC.|
|lint, typecheck, vite|frontend-vite, npm run lint, tsc --noEmit -p tsconfig.app.json and npm test -- --maxWorkers=1 --no-file-parallelism --testTimeout=45000. The first doctor assertion and later cold jsdom portal imports exceeded the asynchronous lookup allowance. No assertions removed.|
|gw, gateway|lab-gateway pytest and --lab002 with AAROGEN_GATEWAY002_ONLY=1. Queue, device association, provenance, replay, staging and duplicates.|
|lab, clinical|--lab002, then AAROGEN_CLINICAL005_ONLY=1 with --lab002. Booking, doctor consent, staff scope, custody, QC, concurrent activity, Chromium signed report and version controls.|
|integration|--backend-integration, RELEASE001_WEB_ROOT set to the QA root, QA_FINAL_WEB and PERF_WEB_TEST equal 1. Security, RLS, finance, providers, backup, migration, history batching and loopback HTTPS. The first completed attempt failed the offline menu step at a redirect. Only a successful rerun qualifies.|
|vault, auth|--vault002 and --auth004. Independent disposable schemas, encrypted record permissions, authentication, diagnostic and Nest parity. Version-specific skips must remain visible.|
|apks, flutter, contracts|scripts/Test-Release001Android.ps1, flutter test --no-pub --reporter expanded --concurrency=1 on the matching staging copy, and --android002 with AAROGEN_TEST_ANDROID_ROOT for live loopback contracts.|
|dtest, rust, gui|apps/desktop npm test and cargo test --locked --offline --manifest-path src-tauri/Cargo.toml --features custom-protocol. Installed GUI uses --lab002 with the desktop-only test settings in the Windows report.|

## Safety interpretation

The final sequential Vite run passed 88 tests in 20 files. TypeScript passed and lint reported zero errors and two warnings. The separate Android contract runner completed 30 Python checks and both live Flutter tests against a temporary FastAPI process. The earlier two Flutter skips refer to the general suite. No physical device was used.

Integration rerun 3 passed 77 tests. The live Redis case was skipped. Chromium visited 138 route cases, verified sign-in, role redirects, CSP, a failed portal module and reload, mobile menu and focus, navigation, API outage, recovery and logout. The PHR upload stayed unverified. The authorized PDF bytes matched, closing removed the viewer and a missing download grant was denied. Anonymous pages or redirects do not establish protected feature coverage. The separate Nginx check observed a 429 without changing rate limits. The prior test failures remain in the ledger.

The AUTH-004 historical schema produced 231 backend passes and 46 skips, one passing diagnostic and 32 passing Nest checks. Its skip reasons include separate VAULT-002 fixtures and newer schema revisions for clinical, admin, core and finance tests. The 98 vault cases ran separately. These broader suites overlap. Keep each skip recorded even when a later profile exercises that module. The general Flutter run passed 85 and skipped the two live-contract cases. The Redis integration requires an actual local Redis binary.

Five clean-export checks passed after pinning the reviewed 510-row distribution CSV. Those tests reject a changed file even at an approved path and do not admit arbitrary spreadsheets.

Repeated synthetic cases exercise tenant and role denial, consent, corrupted content, cryptographic verification, identity holds, QC review, idempotency, financial separation, settlement discrepancy, stale sessions and rollback. Six focused tests cover an empty list, interleaved labs, 101 records in one lab, restored ordering, superseded versions, missing rows, mismatched orders, duplicate attribution and protected holds or withdrawals. Unit mocks supplement real restricted-role database reads.

LAB-002 migrates down to 0020 and back through 0023, then to head with a pre-existing publication and analyzer binding fixture. The gateway profile also exercises downgrade to 0028 and upgrade to head. The performance fixture requires 0037_clinical_acceptance. No schema migration added. Tests use disposable resources only.

Both proposed alerts parsed as YAML. The counter names matched existing private metrics. This is configuration evidence only. The new Python benchmark and report files passed Ruff checks and format verification. No performance run grants clinical, provider, deployment or signing authority.

## Execution ledger

Private logs on D under performance-001/logs. The JSON records SHA-256 for each log. Counts are local to each invocation and can overlap. A dash indicates no test summary. Exit codes alone do not mean that load budgets passed.

|Run|Exit|Seconds|Passed|Failed or errors|Skipped|Deselected|
|---|---:|---:|---:|---:|---:|---:|
|before|0|64|—|—|—|—|
|paced|0|61|—|—|—|—|
|after|0|47|—|—|—|—|
|micro|0|10|—|—|—|—|
|buildBefore|0|9|—|—|—|—|
|buildAfter|0|26|—|—|—|—|
|buildPhr|0|6|—|—|—|—|
|buildLab|0|8|—|—|—|—|
|typecheck|0|8|—|—|—|—|
|lint|0|18|—|—|—|—|
|soak|0|742|—|—|—|—|
|packageSTANDARD|1|0|—|—|—|—|
|packagePHR|1|0|—|—|—|—|
|packageLAB|1|0|—|—|—|—|
|zipSTANDARD|0|1|—|—|—|—|
|zipPHR|0|1|—|—|—|—|
|zipLAB|0|1|—|—|—|—|
|vite|1|218|87|1|0|0|
|gw|0|4|14|0|0|0|
|lab|0|127|11|0|0|0|
|money|0|41|—|—|—|—|
|apks|0|18|—|—|—|—|
|edge|0|116|—|—|—|—|
|clinical|0|96|3|0|0|0|
|gateway|0|95|9|0|0|0|
|alternated|0|42|—|—|—|—|
|solo|0|61|—|—|—|—|
|integration2|1|587|76|1|1|0|
|vite2|1|704|77|11|0|0|
|dtest|0|4|5|0|0|0|
|rust|0|38|10|0|0|0|
|vault|0|284|98|0|0|0|
|flutter2|0|123|85|0|2|0|
|auth|0|201|264|0|46|0|
|gui|0|222|3|0|0|0|
|integration3|0|227|77|0|1|0|
|vite3|0|85|88|0|0|0|
|contracts|0|69|32|0|0|0|
|lint2|0|7|—|—|—|—|
|typecheck2|0|4|—|—|—|—|
|quiet|0|917|—|—|—|—|
|renewed|0|1091|—|—|—|—|
