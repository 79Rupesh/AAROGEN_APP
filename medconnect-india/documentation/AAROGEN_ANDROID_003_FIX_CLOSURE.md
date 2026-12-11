# AAROGEN — ANDROID-003-FIX Closure & Artifact Reconciliation

## Status Reconciliation (`VERIFIED WITH LIMITATIONS` vs `PARTIAL`)

The discrepancy between `AAROGEN-ANDROID-003-FIX-TEST-REPORT.md` (**VERIFIED WITH LIMITATIONS**) and the older summary line in `AAROGEN_DEVELOPMENT_CHECKPOINT.md` (**PARTIAL**) arose because the checkpoint still reflected the earlier failed/timed-out API 37 combined run before the subsequent API 30 full-closure run (`android003-fix-android11-closure.log`) and standalone API 37 APK install/launch & LAB-002 runs succeeded.

- **Reconciled Official Status:** **VERIFIED WITH LIMITATIONS** (Software, Disposable Backend, and Emulator Acceptance).
- **Physical-Device Status:** **NOT EXECUTED** (no physical Android hardware tested; camera capture used runtime prompt denial + web-generated PNG input).
- **Production Status:** **BLOCKED** (requires release signing key, live SMS/SMTP/KMS/S3/AV, physical-device acceptance, and separate release approval).

## Emulator Acceptance Breakdown (Historical Failures Preserved)

- **API 30 Emulator (`emulator-5556`):** Passed full `run_parity.py --android003-fix` (`316.59s`, exit `0`): system PDF picker upload, PHR download & buffer cleanup, consent refresh/approve/reject/revoke, first key enrollment recovery, encrypted export/import, QR resolution, and process restart session refresh.
- **API 37 Emulator (`emulator-5554`):** Passed `run_parity.py --lab002` (`8/8`: booking → check-in → signed PDF decryption & cleanup) and universal APK install/launch (`android003-fix-final-apk-smoke.log`). Earlier combined cold-boot installer runs that hit host timeouts remain documented in `AAROGEN-ANDROID-003-FIX-TEST-REPORT.md`.

## Verified APK Artifacts (`apps/android/build/verified/`, Version `0.3.1+4`, Package `com.aarogen.health`)

Re-verified on disk (`Get-FileHash -Algorithm SHA256` and `apksigner.bat verify --print-certs`):

| Artifact | Bytes | SHA-256 | Role |
| --- | ---: | --- | --- |
| `AAROGEN-ANDROID-003-FIX-debug.apk` | `213,732,148` | `cce656cc7c4ba0d85b85f05c9995af5a9ace6c7b6b0d341017d7646fda1b9a6e` | **Latest installable universal debug artifact** (arm64-v8a, armeabi-v7a, x86-64; Min SDK 24, Target SDK 36) |
| `AAROGEN-ANDROID-003-FIX-arm64-v8a-debug.apk` | `108,077,287` | `ed0ff0b7f0606c150f5293ce4408a384171c660e791207d7d621b88b760109a4` | ABI-split debug variant |
| `AAROGEN-ANDROID-003-FIX-armeabi-v7a-debug.apk` | `85,221,525` | `290279ac010d7bd8fd00631c22df65cbef394974bbc064f8049c384f9c2c0216` | ABI-split debug variant |
| `AAROGEN-ANDROID-003-FIX-x86_64-debug.apk` | `94,183,548` | `48e3f828c6d7ce29179ab2c3f7fb436952609910ad98fcd90212e4b05659c02f` | ABI-split debug variant (API 37 emulator verified) |
| `AAROGEN-ANDROID-003-debug.apk` | `194,789,162` | `ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2` | Preserved prior milestone APK (`0.3.0+3`) |
| `AAROGEN-ANDROID-002-debug.apk` | `193,659,930` | `24766c95ff065480e0bfd6174098f18c8ab79b1c7765e6242dee3688833f020b` | Preserved prior milestone APK |
| `AAROGEN-ANDROID-001-debug.apk` | `169,666,681` | `8da00dce3a8a7ba3430f4a67b202f24074aa732f52d90549d15ef5125a4cad0a` | Preserved prior milestone APK |

- **Signing Certificate (`apksigner`):** `CN=Android Debug, O=Android, C=US`, APK Signature Scheme v2, cert SHA-256 `a2307ae3a3574d5adf8588357ce2f5d83d8a5cabd1da1ea0f248331c49630e05`.
- **Required Backend Connectivity:** Debug builds permit HTTP only to loopback hosts (`127.0.0.1` / `localhost` via `adb reverse` using `AAROGEN_ENV=emulator` or `local`, `AAROGEN_API_BASE_URL`, optional `AAROGEN_BOOKING_BASE_URL` / `AAROGEN_PHR_BASE_URL`).
