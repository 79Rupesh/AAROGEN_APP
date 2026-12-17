# AAROGEN — SECURITY-001-FIX Android APK Build & Verification

Date: 2026-12-12  
Module: `apps/android/`

## 1. Build Artifact Summary

- **Output Path:** `apps/android/build/verified/AAROGEN-SECURITY-001-FIX-debug.apk`
- **Size:** `213,732,157` bytes
- **SHA-256:** `9b8ee1f2cb709c1e4426c0db3a42e9cd6af71b7073277fc458b3e4eda2e7006e`
- **Signing Certificate (`apksigner verify`):** `CN=Android Debug, O=Android, C=US`
- **Signing Certificate SHA-256:** `a2307ae3a3574d5adf8588357ce2f5d83d8a5cabd1da1ea0f248331c49630e05`
- **Preserved Prior APKs:** All 7 previously verified APKs in `apps/android/build/verified/` remain untouched.

## 2. Security-Hardened Changes Included in Build

1. **Real X.509 SPKI SHA-256 TLS Pinning (`lib/app/pinned_http_client.dart`)**:
   - Extracts DER-encoded SubjectPublicKeyInfo (SPKI) from X.509 certificates, computes SHA-256, and verifies base64 `sha256/...` pins against `AAROGEN_TLS_PINS`.
   - Enforces fail-closed `badCertificateCallback` and rejects wrong pins, untrusted certificates, and mismatched hostnames.
2. **Native Android Integrity Signals (`android/app/src/main/kotlin/com/aarogen/health/MainActivity.kt`)**:
   - Exposes `aarogen/integrity` MethodChannel returning `isDebuggable`, `hasTestKeys`, `suBinaryPresent`, and `signingCertSha256`.
   - Play Integrity token verification remains external-dependency gated for release builds.

## 3. Verification Executed

- `flutter analyze --no-pub`: Exit `0` (`No issues found!`)
- `flutter test --no-pub test/security_001_fix_pinning_test.dart`: Exit `0` (`All tests passed!` against live local OpenSSL HTTPS server: primary pin pass, backup pin pass, wrong pin fail, untrusted cert fail, wrong host fail)
- `flutter test --no-pub`: Exit `0` (`32 passed, 2 opt-in live skipped, 0 failed`)
- **Emulator Install/Launch (`AAROGEN-SECURITY-001-FIX-debug.apk`)**: **NOT EXECUTED** in this session
- **Physical Device Acceptance**: **NOT EXECUTED** (no physical Android device connected)
