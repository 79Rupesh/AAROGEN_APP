# AAROGEN ANDROID-003 patient architecture

- `apps/android/lib/app/app.dart` selects the patient workspace from the server profile. Patient routes and view state live inside that workspace's widget tree.
- `lib/features/auth/session_controller.dart` owns secure refresh rotation, scope cancellation and active role validation. Explicit mutations require user action after authentication refresh.
- `lib/app/configuration.dart` separates the main origin from the explicitly configured loopback debug LAB and PHR origins. Production and staging builds reject those sandbox options.
- `lib/core/api_client.dart` handles bearer requests, fixed origins, JSON and scoped document bytes, cancellation, bounded reads and redacted error mapping.
- `lib/features/patient/` contains independent booking, medical record, profile, consent, report key and document views. The Android bridge in `MainActivity.kt` provides private PDF rendering, scoped document selection and sensitive clipboard marking.
- Published Android debug version is `0.3.0+3`, package `com.aarogen.health`. English and Hindi labels use existing app localization with patient strings in `lib/app/patient_strings.dart`.

