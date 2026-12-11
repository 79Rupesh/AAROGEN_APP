# AAROGEN ANDROID-002 debug APK

Delivered artifact `apps/android/build/verified/AAROGEN-ANDROID-002-debug.apk` (193,659,930 bytes). App ID `com.aarogen.health`, version `0.2.0+2`, min SDK 24 and target/compile SDK 36. The verified ANDROID-001 artifact retained its original SHA-256.

SHA-256 `24766c95ff065480e0bfd6174098f18c8ab79b1c7765e6242dee3688833f020b`.

The installed toolchain from ANDROID-001 is Flutter 3.50.2, Dart 3.14.2, Gradle 9.5.0, AGP 9.3.1, Android Studio Java 25, Android build tools 36.0.0, SDK Platform 36, NDK 28.2.13676358 and CMake 3.22.1. The existing API 37 system image is the acceptance device.

| Command | Observed result |
| --- | --- |
| `flutter --verbose build apk --debug --no-pub` from `apps/android/` | Exit 0. Gradle reported `BUILD SUCCESSFUL in 1m 15s`. The normal variant was copied after packaging completed. |
| `apksigner verify --verbose` | Exit 0. APK signature v2 verified with one signer. Java emitted an existing native-access warning. |
| `aapt dump badging` | Exit 0. Debuggable AAROGEN package with `arm64-v8a`, `armeabi-v7a` and `x86_64`. |
| `adb -s emulator-5554 install -r` and `adb -s emulator-5554 shell am start -W -n com.aarogen.health/.MainActivity` | Install exit 0. The initial ADB wait reported a timeout at 13.186 seconds. Android then showed the top-resumed activity and logged its display at 16.292 seconds. |
| `Get-FileHash -Algorithm SHA256` and `adb shell sha256sum` | Exit 0. The normal Flutter output, preserved delivery copy and installed APK shared the same SHA-256. |

The build used user-local SDK components already verified in ANDROID-001, Gradle in-process Kotlin compilation and no fixture-specific Dart defines. Testing used `emulator-5554`, the API 37 x86-64 image. [Test report](AAROGEN_ANDROID_002_TEST_REPORT.md) · [ANDROID-001 environment](AAROGEN_ANDROID_001_TOOLCHAIN.md)

