# AAROGEN ANDROID-002 verification

Windows, 10 December 2026. All backend accounts and delivery captures use disposable PostgreSQL and synthetic identities. No carrier delivery or real email delivery is inferred from the tests.

| Command | Evidence |
| --- | --- |
| `dart format lib test integration_test` and `flutter analyze --no-pub` | Exit 0. Final analyzer reported no issues. |
| `flutter test --no-pub --reporter expanded --concurrency=2` | Exit 0. 20 unit and widget tests passed. The two opt-in HTTP integration cases were skipped here and executed under the disposable runner. |
| `python -u backend-nest/test/run_parity.py --android002` | Final exit 0 with 30 focused backend cases and two live Dart HTTP cases. Five deprecation warnings. With `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554`, the same run also passed all four device tests. |
| `flutter test --no-pub -d emulator-5554 --dart-define=AAROGEN_ANDROID_LIVE=true --dart-define=AAROGEN_API_BASE_URL=http://10.0.2.2:<fixture-port> integration_test/account_test.dart` | Exit 0 through the disposable runner. Instrumented APK build 81.3 seconds, installation 4.3 seconds, four device cases in about 26 seconds. |
| `python -u backend-nest/test/run_parity.py --lab002` | Exit 0. Eight existing booking, QC, reporting and browser workflow cases passed. Four existing Python deprecation warnings. |
| `python -u backend-nest/test/run_parity.py --branch-review` | Exit 0. Six branch, role and RLS cases passed and PostgreSQL remained at `0024_lab002_access_enforcement`. |
| `node ./node_modules/typescript/bin/tsc --noEmit --incremental false` in `frontend/` | Exit 0. |
| `npm test -- --reporter=dot --maxWorkers=1 --testTimeout=30000` in `frontend-vite/` | Exit 0. All 63 tests passed across 15 files. The initial concurrent run had 48 passes and 15 failures, including timeouts. The retry used runtime options and preserved the suite. |
| `python -u backend-nest/test/run_parity.py --vault002` | Fresh-cluster rerun exited 0 with 98 passes and four warnings. The public relation, column and ACL snapshot matched. The first run had 97 passes and a PostgreSQL deadlock in PHR fixture setup. |
| `python -u backend-nest/test/run_parity.py --auth004` | Final exit 0. Python passed 167 with 31 skips, the independent clinical diagnostic passed one case, and NestJS passed 32 cases. The first Nest parity run identified the missing profile boolean. The retry verified the corrected read-only projection and its column allowlist. |

The API 37 device tests covered FastAPI connectivity via `10.0.2.2`, Android-backed token storage, the ANDROID-001 welcome transition, English and Hindi UI, SMS enrollment, Health ID recovery, email reset, login, logout, restart rotation and expiry after server revocation. The device workspace test validated absence of Branch Admin on the patient path. Flutter widget tests exercised active lab membership, inactive and unknown grants, and the expired OTP form state. All four device cases reuse the real disposable FastAPI server.

An initial Flutter registration widget test missed a tap during keyboard scrolling. The rerun dismissed focus and waited for scrolling before tapping. An initial backend run found reflected validation fields. The handler now matches the full ASGI path and the final suite verifies redaction. An initial device run timed out at the test mailbox; the suite now uses the verified app-private ADB cache directory and atomic writes. This retry passed all four cases.

Twilio adapter tests use mocked HTTP, and SMTP and SMS workflow delivery uses synthetic capture. Physical devices and real provider delivery were outside the available test environment. [Implementation](AAROGEN_ANDROID_002_IMPLEMENTATION.md)

