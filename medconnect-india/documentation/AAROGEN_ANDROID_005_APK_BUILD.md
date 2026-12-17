# ANDROID-005 | Debug artifact | 12 December 2026

| Check | Measured value |
| --- | --- |
| Path | apps/android/build/verified/AAROGEN-ANDROID-005-debug.apk |
| Android package | com.aarogen.health |
| Version | 0.6.0+7, versionName 0.6.0, versionCode 7 |
| Size | 214055200 bytes |
| SHA-256 on host | 845729b0b6ebf24a8dd9ef0e41dad594a58308c975b516aec449f390772f1c17 |
| SHA-256 of installed base.apk | 845729b0b6ebf24a8dd9ef0e41dad594a58308c975b516aec449f390772f1c17 |
| Signature | Android Debug, APK Signature Scheme v2 verified |
| Device | AAROGEN_TEST_ONLY_API30, emulator-5556 |
| Build | Exit 0, Gradle assembleDebug 180.6 seconds |
| Install | adb install --no-streaming -r succeeded |
| Initial post-install launch | am start -S -W reported timeout after 11369 ms and unknown launch state. ActivityTaskManager recorded Displayed after 17732 ms. UI Automator then confirmed Sign in and Create account |

The existing project version and ten prior APKs were checked before choosing the next version. The old files are preserved. The new binary is a normal debug application, separate from the integration test build.

From apps/android the build command was

```powershell
flutter build apk --debug --no-pub --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

Verification used Android SDK Build Tools 36.0.0 aapt dump badging, apksigner verify --verbose --print-certs, Get-FileHash -Algorithm SHA256, adb shell pm path and adb shell sha256sum. A Java native access warning was emitted by apksigner. Its verification succeeded. No release certificate, R8 claim, production endpoint, Play publication or production switch was used.

This binary expects local debug origins. Authentication uses 127.0.0.1 port 8000, laboratory booking uses port 8001 and PHR uses port 8002. The acceptance harness forwards 8000 and 8001 to the same disposable service and removes those mappings on exit. Without backend services an installed app cannot authenticate. PHR delivery through port 8002 is outside this packaged check. Startup measurements reflect the resource-constrained test emulator.


## Standalone acceptance and export

EXECUTED AND PASSED on emulator-5556. The independently launched debug package held the same installed digest before automation and after logout. Its second am start wait timed out at 11333 ms. Android recorded Displayed at 17616 ms. UI Automator reached sign-in, submitted the synthetic account, selected Receptionist, answered the verification challenge, selected the assigned site, opened the booking desk, located Scan Health ID and signed out. This verifies the control's presence. No physical camera was used. The app was force-stopped by the test cleanup. No test reverse mapping remained. The slow initial render requires performance review on physical hardware.

The exporter command is python -u scripts/export_clean_source.py --out apps/android/build/verified/AAROGEN-ANDROID-005-source.zip. It excludes generated output, secret environment files, local credentials, raw PostgreSQL trees, database dumps and medical documents. Templates, source, migrations, lockfiles and approved assets remain. The ZIP is checked using testzip(), path exclusions and comparison against git ls-files. Local checks for common private key and token signatures are limited. They cannot certify that arbitrary text is secret-free.
