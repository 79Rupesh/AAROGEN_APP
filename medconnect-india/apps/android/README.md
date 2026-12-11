# AAROGEN Android

Native Flutter foundation for the AAROGEN healthcare platform. Package ID `com.aarogen.health` is provisional. The app uses FastAPI for accounts, authorization and patient reads. Use only synthetic data in development.

From this directory, using Flutter 3.50.2 and its Dart SDK:

```sh
flutter pub get
dart format .
flutter analyze
flutter test
flutter build apk --debug
flutter test -d emulator-5554 integration_test/smoke_test.dart
```

Debug defaults to `http://10.0.2.2:8000` from the emulator. Start the existing FastAPI backend with an isolated development fixture. Override the target as needed with `--dart-define=AAROGEN_ENV=sandbox --dart-define=AAROGEN_API_BASE_URL=https://approved-sandbox-origin`. Terms and privacy use optional `AAROGEN_LEGAL_ORIGIN`. Use an authorized HTTPS target in staging and release. Debug-only USB development can use `adb reverse tcp:8000 tcp:8000` and `http://127.0.0.1:8000`.

From the repository root, run `python -u backend-nest/test/run_parity.py --android001` with `PG_BINDIR` pointing to the existing PostgreSQL server utilities. It starts a disposable cluster and a loopback test API and exercises the Dart native bearer contract. Set `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554` to also run the Android smoke tests and check the live test API over `10.0.2.2`. The clinical services and migration history are shared with the existing application.

See the [architecture](../../documentation/AAROGEN_ANDROID_001_ARCHITECTURE.md), [API matrix](../../documentation/AAROGEN_ANDROID_001_API_INTEGRATION.md), [test report](../../documentation/AAROGEN_ANDROID_001_TEST_REPORT.md) and [APK status](../../documentation/AAROGEN_ANDROID_001_APK_BUILD.md).

## ANDROID-002

Android patient signup verifies the mobile number through the existing FastAPI enrollment flow. To exercise signup, email reset and Health ID recovery with disposable accounts, run `python -u backend-nest/test/run_parity.py --android002` from the repository root. Set `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554` to include the Android device suite. The runner uses synthetic SMS and email capture. [Implementation](../../documentation/AAROGEN_ANDROID_002_IMPLEMENTATION.md) · [Verification](../../documentation/AAROGEN_ANDROID_002_TEST_REPORT.md) · [APK](../../documentation/AAROGEN_ANDROID_002_APK_BUILD.md)

