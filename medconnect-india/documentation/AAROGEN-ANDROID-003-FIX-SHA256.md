# AAROGEN ANDROID-003-FIX APK verification

Build artifact `apps/android/build/verified/AAROGEN-ANDROID-003-FIX-debug.apk`.

| Field | Result |
| --- | --- |
| Package | `com.aarogen.health` |
| Version | `0.3.1+4` |
| Size | 213,732,148 bytes |
| SHA-256 | `cce656cc7c4ba0d85b85f05c9995af5a9ace6c7b6b0d341017d7646fda1b9a6e` |
| Signature | Android Debug certificate, APK Signature Scheme v2, `apksigner verify` passed. |
| ABI and SDK | arm64-v8a, armeabi-v7a, x86-64. Minimum SDK 24 and target SDK 36. |
| Emulator install | `adb install --no-streaming -r` succeeded on API 37 x86-64. The installed base APK had the exact SHA-256 above. |
| Emulator launch | Android reported AAROGEN's MainActivity as the foreground resumed activity. The first cold `am start -W` receipt reached its wait limit, and the later install and launch smoke check confirmed the exact delivered APK and foreground activity again. |

## Standalone debug variants

The files below share the universal APK's debug certificate, application code, package name, and version. Each contains one native ABI, and each passed alignment and signature verification.

The x86_64 variant installed and resumed on the API 37 emulator. Android's installed base APK matched its published SHA-256. ARM variants passed package integrity, signature and alignment checks. Physical-device execution is **NOT EXECUTED**.

| File in `apps/android/build/verified/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `AAROGEN-ANDROID-003-FIX-arm64-v8a-debug.apk` | 108,077,287 | `ed0ff0b7f0606c150f5293ce4408a384171c660e791207d7d621b88b760109a4` |
| `AAROGEN-ANDROID-003-FIX-armeabi-v7a-debug.apk` | 85,221,525 | `290279ac010d7bd8fd00631c22df65cbef394974bbc064f8049c384f9c2c0216` |
| `AAROGEN-ANDROID-003-FIX-x86_64-debug.apk` | 94,183,548 | `48e3f828c6d7ce29179ab2c3f7fb436952609910ad98fcd90212e4b05659c02f` |

## Previous artifacts

The build checked each previous artifact against its recorded SHA-256 before writing the closure APK.

| Preserved APK | SHA-256 |
| --- | --- |
| ANDROID-001 | `8da00dce3a8a7ba3430f4a67b202f24074aa732f52d90549d15ef5125a4cad0a` |
| ANDROID-002 | `24766c95ff065480e0bfd6174098f18c8ab79b1c7765e6242dee3688833f020b` |
| ANDROID-003 | `ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2` |

[Environment configuration](AAROGEN-ANDROID-ENVIRONMENT-CONFIG.md) · [Test report](AAROGEN-ANDROID-003-FIX-TEST-REPORT.md)
