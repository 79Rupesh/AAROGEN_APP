# AAROGEN GATEWAY 002 TEST REPORT

13 December 2026 · TEST ONLY · Production BLOCKED

## Regression evidence

All commands below ran locally on Windows against temporary synthetic services where required. Each parity invocation created its own PostgreSQL cluster on loopback. PG_BINDIR was `D:\Program Files\PostgreSQL\18\bin`. Production databases, clinical configuration and signing credentials were not used. Commands are relative to the repository root except where a working directory is given.

| Command or runner mode | Result | Exit |
| --- | --- | ---: |
| python -u backend-nest/test/run_parity.py --auth004 | Historical revision 0019. 177 passed, 32 skipped, 7 warnings. Independent clinical diagnostic 1 passed. Node parity 32 passed, 0 skipped | 0 |
| Same runner --branch-review | 6 passed including tenant and billing checks | 0 |
| Same runner --android002 | 30 Python and 2 live Flutter cases passed | 0 |
| Same runner --vault002 | 98 passed. Public relation, column and ACL comparison matched | 0 |
| Same runner --lab002 with AAROGEN_ANDROID006_ONLY=1 | 9 passed | 0 |
| Same runner --lab002, AAROGEN_SECURITY001_ONLY=1 | 8 passed on 0029, including SECURITY-001 and SECURITY-001-FIX MFA lifecycle | 0 |
| Same runner --lab002, AAROGEN_CLINICAL004_ONLY=1 | 1 passed before and after 0029 | 0 |
| Same runner --lab002, AAROGEN_CLINICAL005_ONLY=1 | 3 passed before and after 0029, latest includes print refusal on hold and withdrawal | 0 |
| Same runner --lab002, AAROGEN_CLINICAL005_BROWSER=1, PYTEST_ADDOPTS=-rs, other selection flags unset or 0 | Full 10 passed at 0028 and again at 0029. Last run 92.90 s, 4 warnings | 0 |
| Same runner --lab002, AAROGEN_GATEWAY002_ONLY=1 | Initial one compound test passed. Final two compound database tests passed with 4 warnings in 13.54 s. Empty downgrade to 0028 and re-upgrade to 0029 passed | 0 |
| lab-gateway, python -m pytest -q tests/test_gateway002.py --tb=short --basetemp <unique-temporary-folder> -p no:cacheprovider | 6 passed including current-user DPAPI, both profiles, malformed input, restart, timeout, invalid acknowledgment, full and damaged queue | 0 |
| apps/android, flutter.bat analyze --no-pub | No issues | 0 |
| apps/android, flutter.bat test --no-pub --concurrency=1 --reporter expanded | 81 passed and 2 skipped by design. Both live_contract_test and live_account_test passed under --android002 | 0 |
| frontend-vite, npm.cmd run typecheck, npm.cmd run lint, npm.cmd run build | All passed. Vite reported chunk-size guidance | 0 each |
| frontend-vite, npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 | 66 passed in 16 files | 0 |
| frontend, npx.cmd --no-install tsc --noEmit and npm.cmd run lint | Both passed. next lint deprecation warning | 0 each |
| apps/desktop, npm.cmd test and npm.cmd run build | 5 tests passed. Typecheck and production asset build passed | 0 each |
| node frontend/e2e/desktop001-ui.mjs | Simulated IPC accessibility, language, dimensions and offline cleanup | 0 |
| apps/desktop/src-tauri, cargo.exe test --locked --offline --features custom-protocol | 7 passed | 0 |
| Same directory, cargo.exe clippy --locked --offline --features custom-protocol --all-targets -- -D warnings | Passed | 0 |
| python scripts/test_export_clean_source.py | 3 passed including renamed database, executable, PDF, capture and WAL exclusions | 0 |
| ruff.exe check --no-cache --select S --output-format concise backend/app/booking/gateway.py backend/app/booking/virtual_print.py lab-gateway/aarogen_gateway | Passed | 0 |
| python scripts/test_android007_measure.py and python -u scripts/android007_recreate.py | 4 parser tests and 6 same-process cycles passed | 0 each |
| python -u scripts/android007_stability.py --apk apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk --sha256 c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c --runs 10 | No crash or ANR. Three explicit missing cold TotalTime readings, all 30 interactive checks observed | 2 |

### Scope and failures

Historical 0019 skips reflect schema-bound MFA and CLINICAL-004 checks and vault tests requiring the disposable vault runner. The historical run did not emit per-test skip messages. Exact attribution of each skip cannot be established from its summary. All three targeted modes were run separately. Warnings include the existing Windows asyncio policy deprecation. No assertion or security gate was removed to obtain a green result.

The first queue run reported 2 passed and 3 setup errors, exit 1, due to denied access to the default pytest temporary directory. A unique new temporary directory fixed isolation without changing permissions. An intermediate 5 passed, then 6 passed after adding DPAPI coverage. Desktop build and native acceptance retries are detailed in [the fix report](AAROGEN_DESKTOP_002_FIX_TEST_REPORT.md). The first three-run Android probe exited 1. Details of the revised timing exit 2 are in [the stability report](AAROGEN_ANDROID_007_STABILITY_TEST_REPORT.md).

See [end-to-end evidence](AAROGEN_GATEWAY_002_E2E_REPORT.md) for separate installed and combined runs. Counts overlap across test modes. They should not be summed as independent patients, cases or release approvals.
