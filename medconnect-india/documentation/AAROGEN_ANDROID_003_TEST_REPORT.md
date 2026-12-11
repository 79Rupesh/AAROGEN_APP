# AAROGEN ANDROID-003 test report

11 December 2026. FastAPI, LAB-002 and VAULT checks use disposable PostgreSQL. Clinical values and synthetic fixture keys are TEST ONLY.

| Command | Executed outcome |
| --- | --- |
| `flutter pub get` from `apps/android` | Exit 0. Added cryptography and QR support. Dependency resolution reported eight newer incompatible versions. |
| `dart format --output=none --set-exit-if-changed lib test integration_test` | Exit 0. 37 files checked and no formatting changes required. |
| `flutter analyze --no-pub` | Exit 0 with no issues. |
| `flutter test --no-pub --reporter expanded` | Exit 0. 26 passed, 2 opt-in live cases skipped locally and run separately through ANDROID-002. |
| `python -u backend-nest/test/run_parity.py --auth004` | Repeat exit 0. 167 Python passed, 31 skipped, the independent clinical diagnostic passed, and 32 Nest parity passed. The earlier concurrent run had a Python failure. |
| `python -u backend-nest/test/run_parity.py --branch-review` | Exit 0. Six passed and the two-laboratory branch migration rehearsal passed. |
| `AAROGEN_ANDROID003_EMULATOR=emulator-5554` with `python -u backend-nest/test/run_parity.py --lab002` | Final exit 0 with 8 passed, including the browser-to-Android full-stack case. Earlier attempts exposed a host-alias connection problem and read-only channel buffer cleanup. See the E2E report. |
| `python -u backend-nest/test/run_parity.py --vault002` | Repeat exit 0 with 98 passed, including owner-only document metadata. The first concurrent run had 96 passes and two failure-injection failures involving missing-key handling and injected outbox rollback. |
| `python -u backend-nest/test/run_parity.py --android002` | Exit 0. Thirty backend checks and two opt-in Flutter live HTTP account cases passed. |
| `npm test` from `frontend-vite` | Exit 0 with 63 passed in 15 files. React emitted test `act` notices. |
| `node_modules/.bin/tsc.cmd --noEmit` from `frontend` | Exit 0. |

The local Android suite covers bearer and role guards, logout, large text, recovery states, backend QR payload validation, local debug routing, server quote and exact booking idempotency, Python-to-Dart decryption, tamper rejection and explicit consent approval and revocation confirmation.

Backend tests emitted Python async event loop deprecation warnings. The standing AUTH-004 skips concern environment-specific variants and conditional suites. Unit tests do not cover Android picker round trips, native consent approval and revocation on the main application, physical device behavior or approved live providers.

Log extracts from this Windows run are under `apps/android/.dart_tool/android003-*.log`. See [E2E report](AAROGEN_ANDROID_003_E2E_REPORT.md).

