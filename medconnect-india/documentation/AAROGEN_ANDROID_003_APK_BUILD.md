# AAROGEN ANDROID-003 debug APK

The application ID is `com.aarogen.health`. `apps/android/pubspec.yaml` sets version `0.3.0+3`. The intended versioned artifact is `apps/android/build/verified/AAROGEN-ANDROID-003-debug.apk`. Prior ANDROID-001 and ANDROID-002 artifacts reside in the same directory.

Normal debug build from `apps/android`

```powershell
flutter build apk --debug --no-pub --dart-define=AAROGEN_ENV=sandbox --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

Use isolated loopback services backed by a disposable test database. Main FastAPI listens on host port 8000, the LAB-002 sandbox on 8001 and the PHR vault sandbox on 8002. Bridge only the configured sandbox services to the selected emulator.

```powershell
adb -s emulator-5554 reverse tcp:8000 tcp:8000
adb -s emulator-5554 reverse tcp:8001 tcp:8001
adb -s emulator-5554 reverse tcp:8002 tcp:8002
```

The opt-in device suite compiles temporary test defines for one ephemeral port. The normal artifact is rebuilt after integration tests with fixed endpoint definitions and no test credentials. Debug signing is for local verification. A launch without configured test services can display the sign-in screen while requests fail safely.

## Verified build

| Item | Result |
| --- | --- |
| Build | Flutter debug build exited 0 on 11 December 2026. Flutter 3.50.2, Dart 3.14.2 and Android build tools 36.0.0. |
| Artifact | `apps/android/build/verified/AAROGEN-ANDROID-003-debug.apk` |
| Size | 194,789,162 bytes |
| Package and version | `com.aarogen.health`, `versionName=0.3.0`, `versionCode=3` |
| SDK and architectures | Minimum 24, target 36. `arm64-v8a`, `armeabi-v7a` and `x86_64`. |
| Signature | `apksigner verify --verbose --print-certs` passed. One Android Debug signer and APK signature scheme v2. |
| Host SHA-256 | `ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2` |
| Installed SHA-256 | `ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2` |
| Emulator | `emulator-5554`, API 37. Install succeeded. Cold `am start -W` timed out at 15.988 seconds. The Android activity log recorded display at 27.161 seconds and `topResumedActivity` confirmed the app foreground. Subsequent warm launch returned `ok`. |

Previous artifacts still match their recorded checksums.

- ANDROID-001 SHA-256 `8da00dce3a8a7ba3430f4a67b202f24074aa732f52d90549d15ef5125a4cad0a`
- ANDROID-002 SHA-256 `24766c95ff065480e0bfd6174098f18c8ab79b1c7765e6242dee3688833f020b`

Java reported a native access warning during signature verification and exited successfully. Patient feature acceptance ran in the instrumented build against a disposable backend. The normal artifact was separately installed, launched and hash-verified. Physical-device acceptance is pending.

