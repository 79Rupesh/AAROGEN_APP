# ANDROID-007 | Baseline before optimization

Reproduction from medconnect-india on 13 December 2026 with Android SDK Build Tools 36.0.0. Start AAROGEN_TEST_ONLY_API30 on emulator-5556 with two virtual cores, software graphics, no snapshots and requested 1536 MB. Android reported 2028600 KB MemTotal. This Android SDK built for x86_64 device ran Android 11 at 1080 × 1920. The command `python -u scripts/android007_measure.py 006` verified the installed checksum and exited 0. Only the original universal debug APK was used. No backend during the welcome measurements. The other harness uses dynamic loopback, real disposable FastAPI/PostgreSQL, Chromium and synthetic accounts.

| Run | Cold ms | Warm ms | Hot ms | Enabled Sign in upper bound ms | Sampled PSS KB cold / warm / hot | Janky / total Android frames | Background CPU ticks over 3 s |
|---|---:|---:|---:|---:|---|---|---:|
| 1 | 7020 | 6970 | 614 | 11783 | 343772 / 353111 / 346708 | 4 / 4 | 5 |
| 2 | 5830 | 4108 | 232 | 8219 | 347506 / 367064 / 345683 | 2 / 4 | 4 |
| 3 | 3194 | 2140 | 340 | 5642 | 352534 / 360317 / 346518 | 3 / 3 | 2 |

The median cold launch was 5830 ms. Warm launch recreated the activity within the same PID and required Android's WARM indication. HOT means returning from Home. `am start -W` measures initial display. UIAutomator then confirmed an enabled welcome action. That timestamp includes ADB and hierarchy polling latency. It is an upper bound on a usable first screen. It does not measure typing in the credential form. The sampled maximum was 367064 KB PSS. The Android counters are sparse, and a process CPU percentage was unavailable. Neither peak memory between samples nor battery life can be inferred. The baseline installed APK occupied 209200 KiB per du, app-private directory 113544 KiB. These are separate from the archive length and Android's full storage accounting.

The test harness instruments role screens, counts HTTP sends without logging bodies or URLs, times the authorized report list and measures verified PDF open through the first Flutter Image widget. Vault unlock is timed separately from this latter boundary by excluding it. Timing depends on debug host load and 250 ms pump intervals. Do not attribute profile or release performance to this baseline.
