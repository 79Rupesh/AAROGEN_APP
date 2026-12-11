# AAROGEN ANDROID-001 Windows toolchain

| Check | Observed |
| --- | --- |
| `flutter --version` | Flutter 3.50.2, stable, bundled Dart 3.14.2 |
| `dart --version` | Dart SDK 3.14.2 (stable), windows_x64. Confirmed directly with the SDK executable. |
| `java -version` | Temurin OpenJDK 25.0.3 LTS on PATH |
| Windows | Windows 11 26H2 |
| `flutter doctor -v` | Initially missing Android SDK Command-line Tools. After user-local SDK setup, Android toolchain passed and all Android licenses were reported accepted. Desktop C++ toolchain is outside Android scope. |
| Android SDK | `%LOCALAPPDATA%/Android/sdk`, platforms Android 35, 36 and 37.0, build tools 36.0.0. Installed verified Command-line Tools, NDK 28.2.13676358 and CMake 3.22.1 to the user-local SDK. |
| Android Studio | Installed at `D:/Program Files/Android/Android Studio`. Flutter's verbose build selected its bundled JetBrains Runtime 25.0.4. |
| Emulator | `Medium_Phone_API_37.0`, `emulator-5554`, `sdk_gphone64_x86_64`, `sys.boot_completed=1` |
| `flutter devices` / `adb devices -l` | Initial Flutter discovery saw Windows, Chrome and Edge before emulator boot. ADB subsequently saw the emulator. No physical device observed. |
| Gradle | Template AGP 9.3.1, Kotlin plugin 2.4.20 and Gradle wrapper 9.5.0. The official binary distribution was pinned by SHA-256 and verified in the local cache. |
| Android app settings | Flutter template SDK values min 24, compile and target 36, NDK 28.2.13676358, Java/Kotlin target 17. |

The AGP 9.3 family requires Gradle 9.5.0. Java 17 is the AGP minimum and app bytecode target. Keep Flutter, Android Gradle Plugin and plugin versions aligned with the lockfile. [AGP compatibility](https://developer.android.com/build/releases/agp-9-3-0-release-notes)

| Selected dependency | Lockfile version | Purpose |
| --- | --- | --- |
| `material_ui` | 1.13.0 | First-party Material 3 package for this Flutter SDK; current replacement for the deprecated SDK import |
| `http` | 1.6.0 | Native abortable requests and test injection |
| `flutter_secure_storage` | 10.3.4 | Android-backed session storage |
| `url_launcher` | 6.3.3 | External HTTPS browser for legal pages |
| `flutter_localizations` | SDK | Material/widget localization, English and Hindi |
| `flutter_test`, `integration_test` | SDK | Unit, widget and Android smoke testing |
| `flutter_lints` | 6.0.0 | SDK-compatible static analysis |

The selected Dart/Flutter packages use permissive licenses. Flutter, Material UI, HTTP, url_launcher and flutter_secure_storage use BSD-style terms. Review the resolved dependency notices and run a full supply-chain audit for release. The Android secure storage plugin's own manifest adds no biometric permission. `intl` is pulled by localization through the SDK. Freezed, JSON generators, Dio, Riverpod, go_router, QR and native clinical cryptography dependencies were evaluated and deferred where the foundation already has a small SDK-based implementation or the clinical workflow belongs to a later phase. [Flutter secure storage](https://pub.dev/packages/flutter_secure_storage/versions/10.3.4) · [Material UI](https://pub.dev/packages/material_ui/versions/1.13.0)

The documented setup for a clean builder is Flutter stable, SDK Command-line Tools (latest), Platform-Tools, build tools 36, platform 36 and the optional API 37 emulator. Install the NDK and CMake if required by the resolved plugins. Complete applicable licenses with `flutter doctor --android-licenses` under the approved local account. [Flutter Android setup](https://docs.flutter.dev/platform-integration/android/setup)

