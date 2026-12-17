# ANDROID-007 | Verified emulator APK

| Item | Value |
|---|---|
| File | apps/android/build/verified/AAROGEN-ANDROID-007-debug.apk |
| Package | com.aarogen.health |
| Version | 0.9.0+10 |
| Length | 176328465 bytes, 176.33 MB |
| SHA-256 | 2C89B0C7A7EA56837B150BA4A9528BB874624E97D011976536AB9AE19BA24657 |
| Signature | APK v2 verified, Android Debug certificate |
| Device | emulator-5556, AAROGEN_TEST_ONLY_API30, x86_64 |

The 13 older verified APKs were preserved. The wrapper checks the package and version with aapt dump badging and confirms apksigner verify --verbose --print-certs before copying the regular Flutter entry point. Get-FileHash -Algorithm SHA256 matches the archived copy and the installed base path via pm path and sha256sum. python -u scripts/android007_measure.py 007 checks the AVD name, installs with adb install --no-streaming -r, checks the checksum again and records three launches. See TEST_REPORT for connectivity and the installed smoke outcome. The debug APK is restricted to a synthetic emulator environment.

## Rebuild

From the medconnect-india directory on Windows with the local SDK and resolved packages. Flutter 3.50.2, Dart 3.14.2, OpenJDK 25.0.4 from Android Studio, JVM target 17, Gradle wrapper 9.5.0, Android Gradle Plugin 9.3.1, Kotlin 2.4.20, build tools 36.0.0 and NDK 28.2.13676358. compileSdk 36, targetSdk 36 and minSdk 24 follow the local Flutter toolchain. Keep apps/android/pubspec.lock and the wrapper. No dependency upgrades. Use flutter pub get --enforce-lockfile to prepare a clean approved dependency cache before using --no-pub. Local paths in local.properties are deliberately excluded. JAVA_HOME, ANDROID_HOME, adb and the Gradle wrapper must resolve locally. This run limited Gradle to two workers, a 2048 MB heap and in-process Kotlin compilation.

```powershell
$env:AAROGEN_COMPACT_DEBUG='1'
Set-Location apps/android
flutter build apk --debug --no-pub --dart-define=AAROGEN_ENV=emulator --dart-define=AAROGEN_API_BASE_URL=http://127.0.0.1:8000 --dart-define=AAROGEN_BOOKING_BASE_URL=http://127.0.0.1:8001 --dart-define=AAROGEN_PHR_BASE_URL=http://127.0.0.1:8002
```

The environment is emulator. Loopback ports 8000, 8001 and 8002 correspond to isolated main FastAPI, booking and PHR. Use adb reverse on the authorized test emulator only for the dedicated host ports. Remove the test mappings after use. The installed smoke uses temporary loopback mappings to the same synthetic booking app with authentication. The separate instrumented tests have dynamic isolated origins. No approved staging service or production configuration is embedded. A standalone installation without those local services can reach the welcome screen but cannot sign in.
