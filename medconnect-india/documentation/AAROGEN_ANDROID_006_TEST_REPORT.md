# ANDROID-006 | Test evidence

Executed 12–13 December 2026. Tests used local tools, disposable PostgreSQL 18 clusters, temporary services and synthetic fixtures. Commands are relative to medconnect-india unless noted. Each parity run uses a fresh PowerShell environment with PG_BINDIR set to the local PostgreSQL bin. Each selector applies only to that row. Counts overlap across suites.

| Invocation | Observed final result |
|---|---|
| `python -u backend-nest/test/run_parity.py --auth004` | Exit 0. 177 passed and 32 isolated cases skipped. Diagnostic 1 passed. Nest build and parity 32 passed. Includes test_security_001_hardening.py, test_security_001_fix.py, test_security_closure.py and critical access checks under backend/tests. |
| `python -u backend-nest/test/run_parity.py --branch-review` | Exit 0. 6 passed. Branch catalog and synthetic history reviewed by runner. |
| `python -u backend-nest/test/run_parity.py --vault002` | Exit 0. 98 passed including dedicated verification suites. |
| `python -u backend-nest/test/run_parity.py --android002` | Exit 0. 30 backend cases and two live FastAPI Flutter contracts passed. |
| `python -u backend-nest/test/run_parity.py --lab002` with AAROGEN_CLINICAL004_ONLY=1 | Exit 0. 1 passed. |
| Same --lab002 with AAROGEN_CLINICAL005_BROWSER=1 | Exit 0. 10 passed in 220.64 seconds. Includes browser flow. |
| Same --lab002 with AAROGEN_CLINICAL005_ONLY=1 | Exit 0. 3 passed, including both recall categories, in 26.75 seconds. |
| Same --lab002 with AAROGEN_ANDROID006_ONLY=1 and PYTEST_ADDOPTS=-s | Exit 0. 8 passed in 38.95 seconds. |
| frontend-vite, `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd run build` | All exit 0. |
| frontend-vite, `npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000` | Exit 0. 66 passed. |
| frontend, `npx.cmd tsc --noEmit`, `npm.cmd run lint` | Exit 0. Existing next lint deprecation warning. |
| apps/android, `flutter test --no-pub test/android006_test.dart --reporter expanded` | Exit 0. 11 passed. |
| apps/android, `flutter analyze --no-pub` | Exit 0. No issues found. |
| apps/android, `flutter test --no-pub --concurrency=1 --reporter expanded` | Exit 0. 71 passed, 2 dedicated live tests skipped here. |
| `python scripts/test_export_clean_source.py` | Exit 0. 2 passed, including disguised private key, database and service-account content. |

The default AUTH run skipped 31 vault and one clinical fixture cases gated by the isolated runners above. The two live Flutter files use the dedicated ANDROID-002 runner. Filtered acceptance runs select Chromium intentionally after the full LAB run. See [live integration](AAROGEN_ANDROID_006_E2E_REPORT.md) and [installed APK](AAROGEN_ANDROID_006_APK_BUILD.md) for device commands and outcomes. Existing backend warnings were not treated as test failures. Hosted scanning and independent security assessment remain blocked.

## Failures and resolution

Early isolated migration runs exposed a session-setting permission issue and SQL quoting error. Scoped helpers restore the prior tenant after checking a recipient. The migration harness runs head, downgrade to 0020, staged re-upgrade via 0023 and head, and checks preservation of the existing analyzer binding. Downgrade of a populated mobile ledger is deliberately refused.

A consent fixture needed an actual checked-in record before a doctor could request access. The test now follows intake. An opted-in email cancellation interfered with the next synthetic push attempt. The fixture opts out before creating the cleanup cancellation. The combined Flutter run exposed four failures, three caused by reading inherited locale before the first settings frame and one by treating an untyped platform-channel map as JSON. Deferred initialization and typed map decoding resolved them.

## Coverage limits

See `backend/tests/android006_acceptance.py`, `backend/tests/clinical005_acceptance.py`, `apps/android/test/android006_test.dart`, `apps/android/integration_test/lab005_live.dart` and `backend/tests/android004_apk.py`. Mocked Flutter tests exercise UI and client state. Synthetic receipts exercise only the internal port. No claim of a separate native assertion for every rare stock, branch, channel or professional transition.
