# AAROGEN ANDROID-001 folder structure

| Path under `apps/android/` | Contents |
| --- | --- |
| `android/app/src/main/` | Manifest, Kotlin Flutter host, splash, launcher and backup/network configuration |
| `android/app/src/debug/res/xml/` | Debug-only loopback networking policy |
| `android/gradle/wrapper/` | Gradle distribution and checksum |
| `assets/branding/` | Existing approved mark |
| `lib/main.dart` | Entry point and constructor injection |
| `lib/app/app.dart`, `configuration.dart`, `theme.dart`, `strings.dart` | App shell, environment, tokens and English/Hindi copy |
| `lib/core/api_client.dart`, `widgets.dart` | Transport, error types and presentation primitives |
| `lib/features/auth/` | Auth contracts, services, guarded session lifecycle and forms |
| `lib/features/patient/` | Dashboard and typed protected reads |
| `test/` | Unit, widget and opt-in isolated FastAPI contract tests |
| `integration_test/` | Android welcome-to-login device smoke test |
| `pubspec.yaml`, `pubspec.lock`, `analysis_options.yaml` | Dependencies and analyzer configuration |

Doctor and lab foundations share the session-aware shell in `lib/app/app.dart`. Dedicated feature directories belong with the first real workflows. Generated local files and build output are ignored.

