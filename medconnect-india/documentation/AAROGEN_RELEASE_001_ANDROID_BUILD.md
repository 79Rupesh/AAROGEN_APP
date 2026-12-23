# RELEASE-001 · Android 0.10.6+18

**TEST ONLY**. All four distributable test packages intentionally have no API configuration. Opening a package should stop at “App configuration is unavailable.” Configured device tests require a distinct ephemeral debug installation and a disposable backend. Never upload these artifacts to a store, use patient accounts or copy the emulator trust material into a package for distribution.

## Build and checks

Source in apps/android. Flutter 3.50.2, Java from the existing Android Studio installation, Android Build Tools 36.0.0. Scripts run from the medconnect-india folder. Choose a new unused D path for each build.

```powershell
.\scripts\Build-Release001Android.ps1 -OutputRoot D:\AarogenDev\hp-local\release-001-repeat
.\scripts\Test-Release001Android.ps1 -OutputRoot D:\AarogenDev\hp-local\release-001-repeat
```

The recorded build used the corresponding individual commands in [test report](AAROGEN_RELEASE_001_TEST_REPORT.md), including an isolated source mirror and offline lockfile enforcement. The script now includes the TLS fixture and asks Flutter to regenerate mode-specific plugin registration. It checks that pubspec.lock remains identical. No database, signing material, SDK or earlier verified APK was moved.

| File mode | Bytes | Inspection |
|---|---:|---|
| Debug APK | 173,708,466 | Debuggable. Configured debug transport permits only specified loopback exceptions to cleartext denial. |
| Profile APK | 101,712,683 | Debuggable for instrumentation. No cleartext exceptions. |
| Release-mode APK | 76,227,133 | Non-debuggable, no cleartext exceptions. Release build used AAROGEN_PACKAGING_TEST=1, which is restricted to an unconfigured app. |
| Release-mode AAB | 68,207,158 | JAR signature verified. Native001Bundle.java decoded the protobuf manifest and checked libapp.so for all three architectures. |

All APKs reported com.aarogen.health, version 0.10.6, build 18, minimum API 24 and target 36. Three ABIs were present in all four packages, armeabi-v7a, arm64-v8a and x86_64. APK v2 signatures and the AAB certificate matched the test signer. The release APK contains about 32.27 MB of Flutter engine libraries, 25.41 MB app native libraries and 14.10 MB barcode libraries across ABIs. These are compressed member subtotals. AAB download size on an actual device remains unmeasured.

## App controls

- INTERNET and ACCESS_NETWORK_STATE serve connectivity. POST_NOTIFICATIONS, USE_BIOMETRIC and optional camera support notifications, local unlock and scanning. The generated app-specific dynamic receiver permission remains. Location and broad storage permissions were absent. No clinical permission was removed to simplify packaging.
- Manifest disables backup. data_extraction_rules.xml excludes preferences, files, databases and root data from cloud backup and device transfer. InboxEntryActivity is internal. app_guard.dart uses FlutterSecureStorage. api_client.dart and pinned_http_client.dart have 15-second timeout paths. Preserve on-device revocation, session lock, authorization and expiry checks.
- Application configuration blocks production at startup. Development environments require debug builds. No release fallback to sandbox, emulator or localhost. Non-debug builds retain pin and signer checks. Package review found no selected private-key or service-account markers in APKs. Continue log redaction review on physical devices.
- Launcher resources include adaptive and density-specific icons. drawable-v21/launch_background.xml centers splash_mark. The session check in lib/app/app.dart uses the AAROGEN branding asset. Human visual sign-off across densities, system splash variants, dark mode and accessibility remains outstanding.

## Device evidence

The dedicated AAROGEN_TEST_ONLY_API30 emulator on emulator-5556 was empty at the start. Every installation was checked against its local SHA-256. The packaged release-mode APK stopped at the configuration guard. A separate debug build using the emulator-only origin exposed the interactive welcome screen. Neither the welcome build nor the pinned clinical driver is in the distribution folder.

Run `python scripts/native001_measure.py guard <apk> <uppercase-sha256>` or `welcome` with the matching installed artifact. Three trials per mode returned the requested cold, warm and hot states with status ok. The event check saw zero app crashes and zero ANRs in those windows.

| Mode | ActivityManager cold ms | Warm ms | Hot ms | Cold UI upper bound ms |
|---|---|---|---|---|
| Packaged release guard | 1652, 6582, 1970 | 1488, 1111, 1176 | 7453, 569, 600 | 4909, 11413, 4696 |
| Configured debug welcome | 8741, 6992, 3964 | 1419, 941, 953 | 581, 709, 595 | 14199, 10477, 7700 |

UI upper bounds include automation and polling. One guard hot trial had a 30,092 ms UI bound. The host was under contention. Investigate before setting budgets, repeat on lower-end physical devices and avoid extrapolating from emulator timings.

Temporary test identities for local comparison only

- Welcome build SHA-256 52a5cb2627db023df3d15d749a4bca28c68facdb6f4c7431475b644e5c9ca62a
- Pinned driver SHA-256 2f40655e5ae275dda57d240a4ff1a349b1ababd62dec46851c8394cb8cbfcdb9

The account suite ran four passing Android tests including language, welcome, synthetic verification and recovery, login, workspace, logout, secure credential rotation, session controller restart and revocation. The controller restart is an in-app reconstruction. A new process was also launched during the separate financial scenario. The tests used isolated outboxes exclusively.

Combined run — The same test driver completed registration handoff, patient reservation, payment recovery, patient, doctor and staff review, corrected report access and receipt checks on a clean second run. The first attempt reported a transport failure during a doctor profile fetch. No authorization or network check was disabled. See [test report](AAROGEN_RELEASE_001_TEST_REPORT.md) for the end-to-end evidence.

Offline check — `python scripts/release001_offline.py <welcome.apk> <uppercase-sha256>` returned 0 on rerun. API 30 omitted editable field hints. The first attempt stopped before input, exit 1. The revised runner requires a two-field login form and a masked password control on the designated emulator. The host loopback port was reserved with no listening service. A synthetic submission displayed the connection error and kept the workspace locked. This proves the unavailable-backend UI path. Radio transitions and physical device behavior still need review.

The welcome APK and pinned driver were transient test outputs, each 173,708,318 bytes. Both ran on the dedicated x86_64 emulator using debug signing. After the final offline check the known APK was uninstalled, the original empty package state verified and the owned emulator stopped. No physical device was used.

## Distribution blockers

An authorized organization must approve the application identity, custody of the upload and app-signing keys, recovery and rotation, signer certificate digest, protected CI signing job, Play ownership and enrolled testers. Independently review the approved host, certificate pins and rollover plan. Validate an authorized build against a private environment on physical devices. Verify biometric, camera, push, installation upgrade, network changes, memory, performance and failure recovery. No production identity was created or substituted.
