# ANDROID-007-FIX stability | PARTIAL

## Additional evidence and comparisons

After live tests adb install --no-streaming -r restored the same signed debug APK on the test emulator. python -u scripts/android007_stability.py --runs 6 returned 1 after 261.27 s. Trial 1 recorded another ANR, no crashes or caught driver errors. Cold n=3 median/p95 7480/8176 ms, warm n=5 9016/9418, hot n=6 2177/8542, ready upper n=6 14046.5/27443, peak 360572 KiB. Missing measurements excluded, never replaced by zero. Across 23 attempts four ANRs, only 19 cold and 20 warm timings. Earlier 007 debug medians from PERFORMANCE_COMPARISON were 5321/6487/1029/18902.5 ms and peak 489296 KiB under different host load. A resource-constrained trial is not a controlled low-memory test. No evidence of a fix.

Separate instrumented build with local synthetic server. TEST ONLY timings include Flutter test pumps. Single dashboard observations in ms include receptionist 6015, phlebotomist 901, owner 1320, branch admin 1456, technician 1586, pathologist 967, doctor 993, patient 1200. Inbox 1156 and 1242 ms, report list 59 and 58 ms, verified PDF 3067 and 996 ms. Three additional V1 opens 2401, 2105, 2372 ms with open/closed RSS in bytes 542031872/547979264, 532279296/538738688, 531521536/540708864. Byte clearing assertions passed. These few readings cannot rule out a leak. Total 250 API requests. The lab and browser harness passed both versions, inbox access, revocation and logout in 482.23 s including provisioning. Installed APK launched in 11652 ms with sign-in, MFA, authorized desk, scan control, settings, inbox and logout. See DESKTOP_001_TEST_REPORT for regression scope.

Flutter unit and widget checks covered timeout classification, interrupted TLS, offline start, offline retry, inactivity, background lock and delayed viewer invalidation. Live Android settings and authorized inbox were exercised on the installed build. These do not establish resilience to physical network changes, controlled memory pressure or a long-duration soak.

## Initial bounded series

API 30 emulator, verified build 10 debug. Earlier single restart cold/warm/hot 3464/3206/313 ms, PSS 437546 KiB. python -u scripts/android007_stability.py --runs 20 returned 1. Trial 17 reached the three-ANR safety cap after 492.54 s. Trials 6, 14, 17 recorded ANRs. No crash or driver exception. Cold n=16 median/p95 5665.5/8500 ms, warm n=15 5016/8008, hot n=17 435/7547. Readiness upper bound n=17 9098/31685 ms. Peak sampled PSS 490919 KiB. These are slower observations under variable resource pressure on a shared development host. Causal regression and release performance cannot be inferred from one earlier run.

python scripts/android007_recreate.py returned 0 across six same-process Back/destroy and warm launches. Zero ANRs or crashes. Keep separate from forced recreation. See ANR_ROOT_CAUSE. No release performance claim. Dedicated constrained-memory, network transition and sustained acceptance remain open. Use the existing PHYSICAL_DEVICE_TEST_PLAN with a clean synthetic account, opt-in biometrics and fallback after lockout, allow/deny camera, scan real printed test ID and barcode, switch networks while viewing a verified report, check recents shielding, resume, revoke and verify logout and account isolation. No physical phone attached at audit.

## 13 December 2026 · DESKTOP-002-FIX and GATEWAY-002 follow-up

**Measurement verdict — VERIFIED WITH LIMITATIONS.** The previous exit 1 for 1/10 and 2/20 missing cold TotalTime readings remains part of the record. An initial three-trial probe also exited 1 with one runtime measurement error, no matching crash or ANR and two complete trials. There is no evidence that every historical omission had the same cause.

```powershell
python scripts/test_android007_measure.py
python -u scripts/android007_stability.py --apk apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk --sha256 c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c --runs 10
python -u scripts/android007_recreate.py
```

The parser tests passed 4/4, exit 0. The repeat ran on AAROGEN_TEST_ONLY_API30, emulator-5556. Installed package com.aarogen.health 0.9.2+11 matched the 189375318-byte preserved APK. The scripts hash the installed package and compare process IDs. Forced cold starts follow force-stop, warm starts recreate the Activity in the same process and hot starts return from Home.

| Metric in ms | n | median | p95 |
| --- | ---: | ---: | ---: |
| Cold Android TotalTime | 7 | 8825 | 9905 |
| Warm Android TotalTime | 10 | 1908.5 | 14009 |
| Hot Android TotalTime | 10 | 714.5 | 16252 |
| Cold interactive upper bound | 10 | 14689 | 38268 |
| Warm interactive upper bound | 10 | 4717 | 24406 |
| Hot interactive upper bound | 10 | 3213 | 38398 |

The revised stability runner returned **2** after 467.26 s. Cold trials 6, 9 and 10 returned Android Status timeout and LaunchState UNKNOWN with no TotalTime. Readiness was independently observed in all 30 launches. UIAutomator looked for an enabled clickable Sign in action from the expected package. This upper bound includes command and UI inspection overhead. It is never imputed as TotalTime. Peak PSS was 334509 KiB, measurement errors 0 and matching crash/ANR events 0. Significant latency outliers occurred on the resource-constrained host. No physical-device or release performance claim follows.

Back/destroy and relaunch returned 0 across six cycles. All six had a destroy event, the same PID, WARM launches and zero detected missing-plugin, duplicate-registration, rejected-executor or leaked-Activity markers. Timings were 904, 753, 786, 805, 672 and 730 ms. This is indirect lifecycle evidence. The inspected MainActivity caches one FlutterEngine and reattaches handlers. Hardware plugin callbacks still need individual device testing.

The Flutter app performs release signer checks before constructing a session, fails closed on missing signals, and starts in a checking state until restoration. Existing policy tests and the new `apps/android/test/gateway002_startup_test.dart` checked denied startup, stalled secure storage and read failure. Analyzer found no issues. Flutter reported 81 passed and two live-only skips. Both excluded cases passed under the ANDROID-002 disposable runner. No application-source change or replacement verified APK was required.
