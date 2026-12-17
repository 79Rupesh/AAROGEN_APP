# ANDROID-007-FIX-02 | ANR Root-Cause Investigation & Remediation | 13 December 2026

## 1. Root Cause Identified
Historical traces in `AAROGEN_ANDROID_007_ANR_ROOT_CAUSE.md` recorded focus-dispatch ANRs (`5002–5263 ms` at `92–100%` guest CPU) with **duplicate raster threads (engine overlap)** and main-thread `CheckJNI WaitHoldingLocks` during `FLAG_ACTIVITY_NEW_TASK | FLAG_ACTIVITY_CLEAR_TASK` (`0x10008000`) activity recreation.

Three contributing defects were confirmed in source:
1. **Engine Overlap on Recreation (`MainActivity.kt`):** Each `MainActivity` recreation spawned a new `FlutterEngine` + raster thread before the prior engine tore down (`warm` median `9016 ms`).
2. **UI-Thread Integrity I/O (`MainActivity.kt`):** `setupIntegrityChannel` executed `File(it).exists()` (4 disk stat checks) and `readSigningCertSha256()` (PackageManager IPC + SHA-256) synchronously on the UI thread.
3. **Frame-0 Secure Storage Race (`lib/app/app.dart`):** `AarogenApp.initState()` invoked `session.restore()` before the first frame rendered, competing with window focus dispatch.

## 2. Fixes Applied (`0.9.2+11`)
- Cached and reused a single warm `FlutterEngine` (`"aarogen_main"`) via `FlutterEngineCache` in `MainActivity.kt` (`provideFlutterEngine` / `shouldDestroyEngineWithHost() = false`).
- Moved integrity checks onto `integrityExecutor` (background thread) in `MainActivity.kt`.
- Deferred `session.restore()` in `AarogenApp.initState()` to `WidgetsBinding.instance.addPostFrameCallback`.

## 3. Repeated Stability Acceptance (`AAROGEN_TEST_ONLY_API30`, `emulator-5556`)
Artifact: `apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk` (`189,375,318` bytes, SHA-256 `c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c`, `apksigner` v2 `Verifies`).

| Series | Trials | ANRs (`am_anr`) | Crashes (`am_crash`) | Warm Median (ms) | Hot Median (ms) | Peak PSS (KiB) |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline (`007`) | 23 | **4** | 0 | 9016 | 2177 | 490,919 |
| **FIX-02 Run 1** | 10 | **0** | **0** | **984.5** (`p95=1743`) | **258.0** | 336,268 |
| **FIX-02 Run 2** | 20 | **0** | **0** | **1104.0** (`p95=1820`) | **412.0** | 336,315 |
| **Combined FIX-02** | **30** | **0** | **0** | **~8.5x faster** | **258–412** | **~31% lower** |

Note: `android007_stability.py` exited 1 because `am start -W` omitted `TotalTime:` on 1 of 10 and 2 of 20 cold starts even though `ready_upper` succeeded in all 30/30 trials (`errors: 0`). Physical-device acceptance remains **NOT EXECUTED**.
