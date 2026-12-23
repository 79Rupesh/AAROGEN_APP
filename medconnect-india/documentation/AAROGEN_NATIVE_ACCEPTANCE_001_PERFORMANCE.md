# NATIVE-ACCEPTANCE-001 performance

Local TEST ONLY measurements, 19–20 December 2026. Wall-clock times include application checks, rendering and automation. This host has 7.65 GiB RAM. Free physical memory sometimes fell below 0.5 GiB during builds. These observations cannot establish service-level targets or production capacity.

## Installed Windows WebView2

Times in milliseconds. `six4` ran on 0.4.4 and `fin45` on 0.4.5. Role timing starts at form entry for login and at workspace selection for dashboard. A rendered group ends the latter measurement.

| Role | Login and MFA · six4 | Dashboard · six4 | Login and MFA · fin45 | Dashboard · fin45 |
|---|---:|---:|---:|---:|
| Owner | 1304 | 1025 | 1204 | 877 |
| Branch admin | 554 | 252 | 1174 | 379 |
| Reception | 541 | 251 | 1899 | 883 |
| Collection | 675 | 366 | — | — |
| Technician | 616 | 489 | — | — |
| Pathologist | 1307 | 500 | — | — |

- WebView startup took 2,766 ms and 3,252 ms across two six4 launches. Login was visible by 4,513 ms on the first. Under concurrent builds the finance run took 7,001 ms to start and 8,519 ms to login readiness. In combo21, 0.4.5 reached WebView startup in 2,391 and 1,244 ms. Load and cache conditions differ.
- On 0.4.4 check-in took 897 ms, manual payment 908 ms, receipt of a sample 937 ms and result review 914 ms. On 0.4.5 invoice search took 299 ms, refund request 943 ms, review 403 ms and independent approval 888 ms. Summary took 246 ms, ledger 250 ms, settlement import 981 ms and resolution 910 ms.
- Sampled Windows owner working set was 34,742,272 bytes with child RSS sum 296,808,448 on six4 and 35,364,864 plus 342,843,392 on fin45. These samples can double count shared pages. No system-wide peak claim. The workflow completed across role changes. No dedicated frame, freeze, idle-duration or report-open benchmark was collected.

## Chromium

The earlier finance run reached the invoice in 2,431 ms with 35 API requests and median response 365 ms. The corrected run reached it in 3,528 ms with the same count and a 282 ms median. Both include sign-in, order failure, a fresh pending order, reload, capture and receipt checks in the request sample. The client uses per-intent request IDs. These samples cannot prove optimal pagination or eliminate every redundant request.

The repeat of the Vite suite completed in 152.38 s with one worker. The original run took 424.20 s and exceeded the 5 s doctor form limit. On rerun the same form test took 2.145 s. This is a test-runner timing, separate from actual browser latency.

## Connected run on API 30

Measurements from combo21 before the doctor selector stopped the test. The separate account test completed four checks in 27 seconds. Android debug login in the first patient stage took 15,189 ms, then 4,066 and 3,445 ms after process restarts. Finance controls appeared after 495 and 591 ms. PSS after booking, pending and recovery was 409,992, 370,168 and 380,253 KiB. Activity Manager omitted TotalTime for the first reservation and gave a WaitTime of 11,207 ms. Pending and recovery TotalTime values were 7,009 and 3,832 ms.

| Instrumented Android workspace | Elapsed ms | Requests |
|---|---:|---:|
| Receptionist | 6133 | 5 |
| Phlebotomist | 841 | 5 |
| Laboratory owner | 1154 | 9 |
| Branch admin | 858 | 5 |
| Technician | 733 | 6 |
| Pathologist | 670 | 7 |
| Doctor | 796 | 6 |

These include test pumps and repository calls. They are separate from cold application startup. On installed 0.4.5 the linked check-in took 961 ms, collection 902 ms, invoice creation 888 ms, QC 262 ms and technician review 886 ms. Independent browser receipt and refund history took 740 ms. The driver waited 24 seconds for the booking rate-limit window before the gateway stage. No limits were changed.

## Repeat with the registered patient · combo23

The same installed Android account test completed in 39 seconds. The reservation driver reported 9,568 ms TotalTime. It did not report TotalTime for pending or recovery. Their WaitTime values were 11,288 and 10,847 ms respectively. Those are Activity Manager wait measurements. The Android finance view took 761 and 993 ms. Sampled reservation PSS was 405,084 KiB.

| View or operation | Elapsed ms | Requests |
|---|---:|---:|
| Receptionist | 4257 | 5 |
| Phlebotomist | 864 | 5 |
| Owner | 1136 | 9 |
| Branch admin | 696 | 5 |
| Technician | 861 | 6 |
| Pathologist | 734 | 7 |
| Doctor | 890 | 6 |
| Patient | 576 | 7 |
| Inbox | 611 | 2 |
| Signed report list | 25 | 1 |
| Verified PDF | 1581 | 2 |
| Reopen 1 / 2 / 3 | 933 / 893 / 890 | 2 each |

The release notice took 2,723 ms to render including test pumps. Three closed-viewer RSS samples were 528,052,224, 527,704,064 and 533,250,048 bytes. The last is about 5 MiB above the first. Three cycles cannot establish a leak or long-term stability. A sustained memory profile on representative devices is outstanding. The browser took 831 ms to show receipt and refund history. On 0.4.5 Windows the first WebView was ready in 2,074 ms, login UI in 2,925 ms and the invoice was created in 890 ms.

## Completed workflow · combo25

Under fluctuating host memory pressure, the entire linked pytest case took 461.48 s. Android stage durations after the launch command were 40,080 ms for booking, 25,643 ms for pending, 29,401 ms for recovery, 90,817 ms for clinical review and 12,701 ms for final receipt verification. The clinical stage includes waiting for the browser to sign the amendment. Sampled Android PSS reached 394,463 KiB in these five checks. During the branch administrator handoff, installed Windows login including MFA took 5,611 ms, workspace rendering 2,160 ms, invoice lookup 2,641 ms and refund review 2,228 ms. These slower results are included to avoid selecting only the fastest samples.

## Repeated startup of the universal APK

The hash-checked, unconfigured universal TEST ONLY APK displayed the required configuration guard in all trials. `scripts/native001_measure.py` verified the guard, absence of login or a health card, process continuity on warm and hot launches, and app-specific events from the trial window. Timings below are in milliseconds. Cold, warm and hot values in each cell appear in that order.

| Trial | Activity Manager TotalTime | UI visible by | PSS KiB | Janky / total frames |
|---|---|---|---|---|
| 1 | timeout / 1704 / 314 | 15484 / 4813 / 2440 | 325292 / 321864 / 322415 | 3/3 |
| 2 | 4373 / 1436 / 961 | 6967 / 3725 / 4221 | 323728 / 319454 / 320015 | 3/3 |
| 3 | timeout / 760 / 244 | 15104 / 2808 / 2800 | 325295 / 320799 / 321156 | 3/3 |

Activity Manager omitted two cold totals after 11,087 and 10,773 ms waits. The guard later became visible. No package ANR or crash event appeared during these trials. Three sampled frames per trial are insufficient to assess sustained smoothness. This guard has no Sign in action and cannot measure time to interactive.

## Interactive startup on the local debug build

For a comparable welcome screen a separate x86_64 debug build used the same loopback addresses as ANDROID-007. SHA-256 `1A0FFBC11FD634A3754BE8D872B33881D2FB17DE3F599C60804721340934BB02`. UIAutomator verified an enabled, clickable Sign in. Warm start recreated the activity in the same process and hot returned from Home.

| Trial | TotalTime ms cold / warm / hot | Enabled by ms cold / warm / hot | PSS KiB | Janky / total frames |
|---|---|---|---|---|
| 1 | 5247 / 550 / 321 | 8508 / 2613 / 2286 | 338852 / 338746 / 338672 | 4/4 |
| 2 | 1886 / 495 / 332 | 4518 / 2602 / 2276 | 345536 / 340422 / 340858 | 2/3 |
| 3 | 2089 / 624 / 168 | 4543 / 2752 / 2560 | 345469 / 340600 / 340652 | 3/4 |

Medians were 2,089 ms cold, 550 ms warm, 321 ms hot and 4,543 ms to observe an enabled cold-start action. Maximum sampled welcome PSS was 345,536 KiB. All nine launches returned ok with 0 package ANRs and 0 crash events during this window. The [earlier baseline](AAROGEN_ANDROID_007_PERFORMANCE_BASELINE.md) reported 5,830 ms median cold, 8,219 ms median to an enabled action and 367,064 KiB maximum sampled PSS. These welcome medians did not regress in this sample. Different builds, host load and the small sample preclude a causal claim. Sparse frame counts and the two guard timeouts merit further profiling.

## Installed Windows 0.4.5 · six45b

The full linked test including browser work took 201.23 s. The phlebotomist, technician, pathologist and branch admin dashboards took 386, 394, 416 and 386 ms respectively. Technician receipt and duplicate check took 1,006 and 376 ms. Result entry and review took 952 and 870 ms. Pathologist login with MFA took 1,464 ms and the workstation status check took 270 ms. At the collection role sample, the process RSS was 34,570,240 bytes with child RSS sum 428,118,016 bytes. These are point samples.

## Failure and recovery · fault29

The installed debug driver on API 30 measured 16,670 ms for login and reservation, 15,109 ms for the failed and pending attempts, 12,617 ms for the recovery scenario including login, lost reply, receipt and refund, 61,244 ms for the clinical stage, and 7,385 ms for the final receipt stage. In that order, Android PSS readings were 386,778, 386,636, 382,964, 401,198 and 383,866 KiB. The entire linked case took 296.12 s. This repeat uses a fresh seeded account. It excludes registration and does not replace combo25.

## Windows 0.4.6 · idle46b

The login UI was observed within 1,873 ms of launch. Reception rendered in 282 ms and inbox navigation took 130 ms. The automated session returned to login after 300,047 ms of inactivity with no synthetic input. The server confirmed revocation. A previous single selector wait on the same binary timed out after 330 seconds. Only the second trial independently sampled input, elapsed time, shell visibility and the session. Repeat in foreground and under Windows sleep, background and resource pressure before making a reliability claim.

## Financial rerun · fin46

The Chromium invoice became interactive in 1,137 ms. The request sample contained 35 calls with a median 69 ms. Windows 0.4.6 WebView2 started in 1,489 ms with login visible by 1,985 ms. The three login and MFA measurements were 632, 525 and 573 ms for reception, branch admin and owner. Invoice search took 296 ms, refund request 412 ms, review 417 ms, approval 413 ms, summary 258 ms, ledger 131 ms, import 485 ms and settlement resolution 373 ms. Owner process RSS was 38,002,688 bytes plus a child RSS sum of 421,978,112. These local timings use synthetic data.

## Windows 0.4.6 · six46

The six-role case took 161.27 s including the browser operations. Result entry took 425 ms and review 240 ms. Branch admin MFA and login took 558 ms, with a 267 ms dashboard transition. RSS at this point was 37,773,312 bytes plus 400,973,824 bytes across children.
