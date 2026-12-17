# ANDROID-007 | Measured comparison

Android 11 API 30 x86_64, AAROGEN_TEST_ONLY_API30, software graphics, 1080 × 1920, two virtual cores and 2028600 KiB reported memory. Compare 006 +9 and 007 +10 in debug mode. Commands and limitations in PERFORMANCE_BASELINE. Changes are after minus before. Three baseline and six optimized launches. Medians use every available value and omit only missing readings. PSS maxima use nine and eighteen samples respectively. Size figures use one reading per artifact.

| Metric | Before | After | Change | Relative |
|---|---:|---:|---:|---:|
| Cold initial display ms | 5830 | 5321 | -509 | -8.7% |
| Warm recreation ms | 4108 | 6487 | 2379 | 57.9% |
| Hot return ms | 340 | 1029 | 689 | 202.6% |
| Enabled Sign in upper bound ms | 8219 | 18902.5 | 10683.5 | 130.0% |
| Background CPU ticks in 3 s | 4 | 79.5 | 75.5 | 1887.5% |
| Highest sampled PSS KiB | 367064 | 489296 | 122232 | 33.3% |
| Universal debug APK bytes | 214216197 | 176328465 | -37887732 | -17.7% |
| Installed base APK du KiB | 209200 | 172200 | -37000 | -17.7% |
| App-private du KiB | 113544 | 113596 | 52 | 0.0% |
| Credential form interactive | unavailable | not timed separately | — | — |
| Release APK and AAB | no baseline | see RELEASE_BUILD | — | — |
| Store download | unavailable | unavailable | — | — |

## 007 raw startup samples

| Cold ms | Warm ms | Hot ms | Enabled action ms | PSS KiB | Jank / frames | CPU ticks |
|---:|---:|---:|---:|---|---|---:|
| missing | 8876 | 9104 | 23833 | 343571/327555/321854 | 4/4 | missing |
| 4309 | 4496 | 332 | 8122 | 347338/443703/338560 | 2/3 | 79 |
| 5321 | 4091 | 346 | 8861 | 345674/329065/339880 | 3/3 | 80 |
| 8676 | missing | 1241 | 29546 | 336855/472961/339914 | 3/3 | 162 |
| missing | missing | 817 | 20559 | 339495/489296/340029 | 4/4 | 8 |
| missing | 8478 | 9361 | 17246 | 345783/330864/323629 | 4/4 | missing |

The first series had a missing cold time and background CPU observation. A repeat series followed the installed smoke. The original slow hot launch and high PSS remain included. The first three rows were taken immediately after packaging. Remaining rows are the second series. No concurrent release build during timing. Three application ANRs were identified when the raw event tags were checked. See the stability investigation below. The second private directory measurement was 113640 KiB. APK du and app data exclude system-managed storage and vary with cache history. Use the CPU ticks only as a signal to investigate, including any increase from baseline. The background window is too short to measure battery use. Sparse frame counters cannot establish smoothness. CPU utilization and true peak PSS remain unverified.

## Instrumented screens and HTTP sends

The isolated debug harness used Chromium and disposable FastAPI/PostgreSQL. The 006 screen probe had one observation per interval through V1 before the later V2 browser timeout. The 007 column uses the same first observation per label. Request counts include calls within those boundaries only. The first staff workspace includes initial widget overhead. Programmatic Flutter test pumps, disk paging and variable host load prevent a reliable speedup claim.

| Screen ms | Before | After | Change | Relative | Sends before / after |
|---|---:|---:|---:|---:|---|
| receptionist | 10497 | 6385 | -4112 | -39.2% | 5 / 5 |
| phlebotomist | 1284 | 957 | -327 | -25.5% | 5 / 5 |
| labAdmin | 1461 | 1427 | -34 | -2.3% | 9 / 9 |
| branchAdmin | 1947 | 1320 | -627 | -32.2% | 5 / 5 |
| technician | 1514 | 977 | -537 | -35.5% | 6 / 6 |
| pathologist | 1261 | 1193 | -68 | -5.4% | 7 / 7 |
| doctor | 1224 | 1088 | -136 | -11.1% | 6 / 6 |
| patient | 1475 | 579 | -896 | -60.7% | 7 / 7 |
| inbox | 1962 | 940 | -1022 | -52.1% | 2 / 2 |
| reportList | 220 | 48 | -172 | -78.2% | 1 / 1 |
| verifiedPDF | 3943 | 2573 | -1370 | -34.7% | 2 / 2 |

Inbox timing starts at mount. Report list is the authorized list request. Verified PDF includes retrieval, verification, decryption and the first image widget after vault unlock. No 006 QR initialization measurement. No fair download estimate or signed release baseline. The database comparison in DATABASE_PERFORMANCE uses five paired samples.

The 3 s cold, 1–2 s warm and 50–70 MB download targets require a representative physical phone and configured release. Debug runs here cannot validate those targets. Prioritize repeated controlled ARM64 profile traces, allocation samples and per-route network instrumentation before further changes.

## Stability investigation

The first measurement helper searched for a rendered "ANR in" string. Android's events buffer also records the structured am_anr tag. The original zero count is invalid. An independent package-specific check identified three MainActivity input dispatch timeouts on FocusEvent at 10:37:04, 10:42:02 and 10:43:22 IST. They occurred in the benchmark windows, one during the first three launches and two during the repeat. No am_crash for this package was found in the inspected buffer. The last CPU snapshot showed high guest utilization. This does not establish cause. The script now counts am_anr and am_crash by package and device timestamp and fails on findings. python scripts/test_android007_measure.py passed the event selection regression.

## Separate repeat after restarting only the TEST ONLY AVD

After the release workloads ended, the same AVD was booted without snapshots or changing its data, CPU, screen or memory configuration. The checksum-matched package was reinstalled and the same measurement command ran three times. The updated script and an independent event query both found zero application ANRs or crashes. There were three process starts. The timeouts were not reproduced in this series. A clean run after reboot does not resolve the earlier failures.

| Cold ms | Warm ms | Hot ms | Enabled action ms | PSS KiB | Jank / frames | CPU ticks |
|---:|---:|---:|---:|---|---|---:|
| 5195 | 3105 | 306 | 8730 | 340682/325613/338802 | 3/4 | 27 |
| 2380 | 3365 | 380 | 5009 | 343483/349873/338581 | 3/3 | 3 |
| 3464 | 3206 | 313 | 6370 | 352528/437546/339533 | 3/3 | 2 |

Comparison against the original 006 launch observations. Here the after column includes only the separately identified post-restart series.

| Metric | Before | After | Change | Relative |
|---|---:|---:|---:|---:|
| Cold initial display ms | 5830 | 3464 | -2366 | -40.6% |
| Warm recreation ms | 4108 | 3206 | -902 | -22.0% |
| Hot return ms | 340 | 313 | -27 | -7.9% |
| Enabled Sign in upper bound ms | 8219 | 6370 | -1849 | -22.5% |
| Background CPU ticks in 3 s | 4 | 3 | -1 | -25.0% |
| Highest sampled PSS KiB | 367064 | 437546 | 70482 | 19.2% |
| Universal debug APK bytes | 214216197 | 176328465 | -37887732 | -17.7% |
| Installed base APK du KiB | 209200 | 172200 | -37000 | -17.7% |
| App-private du KiB | 113544 | 113636 | 92 | 0.1% |

The available CPU percentages across the initial 007 samples were 0, 66, 0, 0, 0 and 0. The 006 and post-reboot percent readings were unavailable. The counter is a system snapshot and has no reliable per-workload average.

Keep warm-start, input responsiveness, peak memory and idle CPU acceptance open. Reproduce with profile builds, Android system traces and main-thread sampling on an authorized device. Trace focus events and activity recreation, check memory pressure and engine initialization. The startup table retains the anomalous observations. Missing TotalTime values may be the slowest launches, so the available cold median is biased. It cannot establish an improvement. The older 006 session lacks a corrected event count.
