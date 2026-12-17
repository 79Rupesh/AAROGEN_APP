# AAROGEN — SECURITY-003 Application Signing Readiness

- **Android (`apps/android`):**
  - Current build `AAROGEN-SECURITY-002-debug.apk` (`0.10.0+12`, x86_64) uses debug v2 signing (`TEST ONLY`).
  - Release readiness (`build.gradle.kts`): `isMinifyEnabled = true`, `isShrinkResources = true`, ProGuard rules (`proguard-rules.pro`), `SecurityIntegrityPolicy` (rejects debug-in-production & missing SPKI pins).
  - Required for `PRODUCTION-001`: Dedicated upload keystore + Play App Signing + AAB (`flutter build appbundle`) + Play Integrity API enrollment.
- **Windows Desktop (`apps/desktop`):**
  - Current builds `AAROGEN-SECURITY-002-DESKTOP.exe` and `-setup.exe` (`0.4.0`) are unsigned `TEST ONLY` builds.
  - Required for `PRODUCTION-001`: Organization EV/OV Authenticode code-signing certificate + RFC 3161 timestamping + protected CI signing runner.
