# AAROGEN SECURITY-001-FIX — Android TLS Pinning & Integrity

## TLS SPKI Pinning (`AAROGEN_ANDROID_TLS_PINNING`)
- **Module:** `apps/android/lib/app/pinned_http_client.dart` (`extractSpkiDer`, `computeSpkiSha256Base64`, `verifyPinnedCertificate`, `createPinnedHttpClient`).
- **Verification (`security_001_fix_pinning_test.dart`):** Executed against an isolated local OpenSSL-backed HTTPS `HttpServer` (`127.0.0.1`):
  1. Valid cert + matching primary SPKI pin → `200 OK`.
  2. Valid cert + matching backup SPKI pin → `200 OK`.
  3. Valid cert + wrong SPKI pin → `HandshakeException` (fail closed).
  4. Untrusted self-signed cert without `trustedRootPem` → `HandshakeException` (no trust-all fallback).
  5. Invalid hostname (`wrong.localhost`) → fails closed.

## Device & App Integrity (`AAROGEN_ANDROID_INTEGRITY_SECURITY`)
- **Native Channel (`MainActivity.kt`):** `aarogen/integrity` reports `isDebuggable`, `hasTestKeys`, `suBinaryPresent`, and `signingCertSha256`.
- **Release Config:** `build.gradle.kts` enables R8 `isMinifyEnabled = true` and `isShrinkResources = true` with `proguard-rules.pro`.
- **Boundary:** Client signals do not replace server-side authorization; Google Play Integrity server-side verification and production SPKI pins remain blocked on external Play Console and production certificate provisioning.
