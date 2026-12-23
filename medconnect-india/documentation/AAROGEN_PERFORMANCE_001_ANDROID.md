# PERFORMANCE-001 | Android

**PARTIAL · Flutter 0.10.6+18 · TEST ONLY.** No Android implementation or dependency change. Rechecked existing RELEASE-001 artifacts with scripts/Test-Release001Android.ps1. APK signatures, consistent test signer, Android identity, release flags, network security, backup restriction and bundle verification passed. The app remains unconfigured for production.

|Build|Earlier and current bytes|Change|
|---|---:|---:|
|Debug APK|173,708,466|0|
|Profile APK|101,712,683|0|
|Universal release-mode test APK|76,227,133|0|
|Release-mode test AAB|68,207,158|0|

The universal APK contains compressed native entries totaling 24,524,352 bytes for arm64-v8a, 20,840,968 for armeabi-v7a and 26,872,008 for x86_64. Fonts are 6,167 bytes and DEX 1,474,558. CRC and size suggest two possible duplicate image entries. This does not establish removable resources. Preserve native support, accessibility, localization and network policy. No new ABI splits generated. Neither universal APK nor AAB size predicts per-device store transfer.

## Historical emulator evidence

The current host-only suite passed 85 tests. Two opt-in tests skipped in that suite then passed against an isolated FastAPI process via --android002 together with 30 Python checks. No emulator or physical device was involved in those two contract tests.

The archived guard probe counted nine frames and flagged all nine for jank. This very short transition sample is a warning, with no basis for claiming smooth scrolling. It does not measure sustained list rendering or a clinical workspace.

The earlier r01-guard successful log used scripts/native001_measure.py on the dedicated API 30 emulator. Three release guard trials had Activity Manager medians of 1,970 ms cold, 1,176 ms warm and 600 ms hot. Cold p95 was 6,582 ms and median cold PSS 74,048 KiB. A configuration refusal screen is different from an interactive authenticated dashboard. No cold or warm SLA is granted. The separate QA debug HTTPS runs produced three launch samples with median 6,652 ms and five PSS samples with median 382,796 KiB. These are distinct builds and workloads.

No new emulator or physical-device timing pair. The host hit CPU limits and had restricted spare memory. See the [ledger](AAROGEN_PERFORMANCE_001_TEST_REPORT.md) for the current Dart suite. Flutter widget tests cannot establish frame pacing, startup, radio behavior or OS recovery. Profile on a dedicated emulator and separately authorized handset with DevTools, frame timelines, startup, interactive login and dashboard markers, PSS/CPU, large PDF interruption and cleanup, slow network, navigation and background recovery. Keep mandatory startup guards in place.
