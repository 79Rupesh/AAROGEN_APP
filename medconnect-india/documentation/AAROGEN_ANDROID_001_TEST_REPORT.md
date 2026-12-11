# AAROGEN ANDROID-001 verification report

10 December 2026. Tests use mock transport or disposable synthetic data. [APK and device evidence](AAROGEN_ANDROID_001_APK_BUILD.md)

| Command | Evidence |
| --- | --- |
| `flutter pub get` | Exit 0 for initial dependencies. `flutter pub add material_ui:^1.13.0` exited 0 and updated the lockfile. |
| `dart format .` | Exit 0. The SDK executable formatted 18 Dart files. |
| `flutter analyze --no-pub` | First run exited 1 with 27 info-level findings. Applied language style fixes and Flutter's first-party Material UI import. Final run exited 0, no issues found. |
| `flutter test --no-pub --reporter expanded` | Exit 0. Final suite reported 9 unit and 4 widget passes with one opt-in live test skipped. |
| `python -u backend-nest/test/run_parity.py --android001` | Exit 0. Replayed the existing Alembic history through `0024_lab002_access_enforcement` and passed the actual Dart client test for registration, native login, profile, refresh rotation and server revocation. Disposable PostgreSQL stopped at completion. |
| `python -u backend-nest/test/run_parity.py --lab002` | Exit 0. Eight existing LAB-002 regression scenarios passed in 166.74 seconds, with four Python event-loop deprecation warnings. |
| `flutter test --no-pub -d emulator-5554 --dart-define=AAROGEN_ANDROID_LIVE=true --dart-define=AAROGEN_API_BASE_URL=http://10.0.2.2:<fixture-port> integration_test/smoke_test.dart` | Exit 0 through `--android001` with `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554`. Three Android tests passed in 22 seconds after building and installing the test variant. |

Unit coverage includes origin guards, theme, sanitized HTTP errors, timeouts/offline, active membership and tenant routing, concurrent refresh, expiry/revocation, login recovery after transient outages, logout during protected storage failure, and account switching. Widget coverage includes startup, secure storage failure, protected data clearing, form validation and layout at increased text scale. The disposable live test is skipped in the default Flutter suite and enabled by the backend runner, which checks a local testing environment before creating synthetic accounts.

The Android smoke tests verified FastAPI health through the emulator's `10.0.2.2` mapping, Android secure storage write/read/delete and native welcome-to-login navigation. Early shell-based HTTP probes failed during request framing. The completed Flutter device suite exercised the app's HTTP transport directly. Physical-device and release acceptance are later milestones.

FastAPI application routes, authorization and migrations, NestJS application code, and both web application codebases are preserved. The LAB-002 rerun exercised the shared migration/test setup and existing booking, QC, signing, encrypted report and browser acceptance. The audit references the earlier web and Nest regression runs. [LAB-002 closure coverage](AAROGEN_LAB_002_FINAL_TEST_REPORT.md)

