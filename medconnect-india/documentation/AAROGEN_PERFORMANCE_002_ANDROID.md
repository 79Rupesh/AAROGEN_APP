# PERFORMANCE-002 | Android and Flutter

**PARTIAL · TEST ONLY · Flutter app 0.10.6+18.** Preserved the existing release-mode test APK at 76,227,133 bytes and AAB at 68,207,158 bytes. Prior signer and package checks are recorded in PERFORMANCE-001. The SHA-256 recheck is in [audit](AAROGEN_PERFORMANCE_002_AUDIT.md). No Flutter code, build configuration or mobile contract was changed and neither application package was rebuilt.

## Emulator history

The archived release guard provided three samples per requested state. Median Android total times were 1,970 ms cold, 1,176 ms warm and 600 ms hot. Warm range 1,111–1,488 ms. Median warm PSS was 72,833 KiB. The warm visible upper bound was 3,994 ms. Cold total reached 6,582 ms in one trial. The nine sampled frames all flagged jank. These short samples do not describe sustained scrolling, time to authenticated dashboard or physical phones. The universal APK includes native libraries for three ABIs. Per-device download size needs device-specific splits.

## Current scope

The host suite compares all staged lib, test and integration_test Dart sources with the working tree. The separate --android002 contract runner also validates staging inputs and exercises the disposable backend. See [test ledger](AAROGEN_PERFORMANCE_002_TEST_REPORT.md). No approved physical target was available. Starting the emulator alongside this workload would consume the small memory reserve. A new device performance claim is blocked.

Next run a dedicated profile or test-release session on an authorized phone and a separate emulator. Record launch, first useful dashboard, frame timing and PSS before and after repeated navigation, large synthetic PDFs, background restore and constrained connectivity. Require logout, revoked access and expiry to clear protected views even during reconnect. Do not expose personal records, upload a bundle or change signing.
