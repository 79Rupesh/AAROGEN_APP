# AAROGEN ANDROID-001 debug APK

Run from `apps/android/`. Package `com.aarogen.health`, display name AAROGEN, version `0.1.0+1`. Debug builds use Android's local debug signing. The production package ID and signing process require confirmation in ANDROID-008. [Flutter Android build reference](https://docs.flutter.dev/deployment/android)

| Attempt | Evidence |
| --- | --- |
| `flutter build apk --debug` | Exit 1. Java could not fetch the generated template's `gradle-9.5.0-all.zip`. |
| `flutter build apk --debug --no-pub` | Verified the checksum of the official 9.5.0 binary distribution and seeded the local cache. The first Gradle run stalled compiling the Flutter plugin with the Kotlin daemon. The stalled build was stopped and exited 1. |
| `android/gradlew.bat :app:assembleDebug --offline --max-workers=2 --console=plain` | Exit 1. `CXX1101` reported that NDK 28.2.13676358 had no `source.properties`. |
| `flutter --verbose build apk --debug --no-pub` with in-process Kotlin compilation before SDK setup | Exit 1. Proceeded past the stalled Gradle/Kotlin step, then exposed the incomplete NDK installation. |
| `flutter --verbose build apk --debug --no-pub` with in-process Kotlin compilation after SDK setup | Exit 0. Gradle reported `BUILD SUCCESSFUL in 20m 46s`. The first build also installed Android Platform 35 for an upstream plugin. |
| `apksigner verify --verbose app-debug.apk` | Exit 0. One signer and APK Signature Scheme v2 verified. |
| `adb -s emulator-5554 install -r app-debug.apk` | Exit 0. Streamed install succeeded. |
| `aapt dump badging build/verified/AAROGEN-ANDROID-001-debug.apk` | Exit 0. AAROGEN, package `com.aarogen.health`, version name `0.1.0`, version code `1`, min SDK 24, target and compile SDK 36. Native libraries for ARM 64-bit, ARM 32-bit and x86-64. |
| `flutter test --no-pub -d emulator-5554 integration_test/smoke_test.dart` with the isolated API defines | Exit 0. Built and installed the test variant. All three device cases passed. The normal verified APK was reinstalled after the tests. |

The normal build produced `apps/android/build/app/outputs/flutter-apk/app-debug.apk` (169,666,681 bytes). SHA-256 is `8da00dce3a8a7ba3430f4a67b202f24074aa732f52d90549d15ef5125a4cad0a`. The named copy at `apps/android/build/verified/AAROGEN-ANDROID-001-debug.apk` preserves the normal build before Flutter integration tests regenerate the debug build variant.

The API 37 emulator is `emulator-5554`. The first `adb shell am start -W -n com.aarogen.health/.MainActivity` accepted the intent and reported a 19.2-second wait timeout. Subsequent `dumpsys activity activities` showed `com.aarogen.health/.MainActivity` as the top resumed activity. Android's activity log recorded the first display in 34.905 seconds. After the test run and reinstall, the display took 21.215 seconds and the installed APK matched the delivered file's SHA-256. The standard Flutter output path and the named delivery copy both contain the normal APK.

Gradle reported legacy Kotlin integration notices. Java 25 printed a native-access warning while running `apksigner`. Packaging and signature verification exited successfully.

**ANDROID-001 verdict · VERIFIED.** This is the debug foundation and the acceptance evidence is from the API 37 emulator and an isolated FastAPI fixture. [Verification report](AAROGEN_ANDROID_001_TEST_REPORT.md)

