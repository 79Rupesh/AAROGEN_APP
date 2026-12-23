# PERFORMANCE-001 | Handover

**PARTIAL · TEST ONLY · 23 December 2026. Production and external distribution remain BLOCKED.**

The paired authenticated list of 60 reports used 31 SQL statements instead of 209. Median response time moved from 156.367 to 48.464 ms. The same identities, rows, access controls and JSON values were checked in alternating trials. The fixed scan is still expensive for empty histories. Public Vite login transferred 115,384 JS bytes compared with 175,517. The complete ZIP grew slightly and the small browser timing samples did not show a reliable latency improvement.

Ten readers passed a short repeat. Twenty-five exceeded the 300 ms p95 budget. After a CPU stop and a separate access-token expiry, a normal session with refresh completed 2,700 reads in 1,071.542 s. One pacing gap remains unexplained. No sustained workload or active-user capacity is approved. Reported device history, lab timings and real-world acceptance must remain separate.

|Gate|Verdict|
|---|---|
|Baseline, before/after and reproducibility|Measured for the two implemented changes. Device, mixed-load and field data incomplete.|
|Database and correctness|Scoped disposable migrations and paired response checks passed. Existing schema and gates retained.|
|Targets and scale|Open. Latency breach at 25, CPU saturation, endurance pacing gap, native and field interaction budgets.|
|Clinical and financial|Synthetic evidence only. Independent review, physical analyzer, approved SOP and provider prerequisites remain open.|
|Release|Only test packages and clean source. No external release, production configuration or keys.|

## Handover locations

Under D:/AarogenDev/hp-local the source file is AAROGEN-PERFORMANCE-001-source.zip. The performance-001 folder holds AAROGEN-PERFORMANCE-001-evidence.zip, SHA256SUMS.txt and packages/ with three independent Vite ZIPs. The checksum index uses paths relative to the local root. The evidence archive contains all 18 documents including the [benchmark CSV](AAROGEN_PERFORMANCE_001_BENCHMARKS.csv), results.json and source-delta.json. The latter lists exact added and modified paths against the verified QA source. No previous package is overwritten.

Review [test results](AAROGEN_PERFORMANCE_001_TEST_REPORT.md), [findings](AAROGEN_PERFORMANCE_001_DEFECT_REGISTER.md), [planning estimates](AAROGEN_PERFORMANCE_001_CAPACITY_PLAN.md) and [remaining acceptance](AAROGEN_PERFORMANCE_001_REMAINING_WORK.md) before the next isolated run.

## Package inventory

Sizes in bytes. Android 0.10.6+18 carries a test signer. Windows 0.4.8 is unsigned. Web ZIPs and the gateway Python archive are unsigned. Hashes and archive CRCs check file integrity only. See the earlier release and QA manifests for build configuration, installation scope and previous approvals.

|Artifact|Bytes|SHA-256|
|---|---:|---|
|AAROGEN-0.10.6-18-TEST-ONLY-app-debug.apk|173708466|edc99cf6e26ae29d757ab15e77d30f05f1af32bfd3879c384527148d576605e9|
|AAROGEN-0.10.6-18-TEST-ONLY-app-profile.apk|101712683|79020789dbe3deb084534705593b4d8bdc106efe2bd3b487af77bb2ec86a94de|
|AAROGEN-0.10.6-18-TEST-ONLY-app-release.aab|68207158|eaf489724b273322f55e9acab2dd5f5be338bbf77e1f07cb6fecc6bb9b76a851|
|AAROGEN-0.10.6-18-TEST-ONLY-app-release.apk|76227133|1f0bf6a494d1241adbac091ed93f05829d86a27de142db007d03e2d76fb36c6a|
|AAROGEN-0.4.8-TEST-ONLY-debug-x64-setup.exe|4378549|3ed3202df05081be3cd1b7b3667236d6fab9cdedc7039d6a4c225a6f06a36405|
|AAROGEN-0.4.8-TEST-ONLY-debug-x64.exe|18053632|141980fc96b2303f72c8e3e5d829471a273da79eb4723adb907f985d63aad7d2|
|AAROGEN-0.4.8-TEST-ONLY-release-x64-setup.exe|3551786|9f5b8a87da519da3b41432f9acb0fedb2385aa61b0a33b5aa65c4d090f37a1c7|
|AAROGEN-0.4.8-TEST-ONLY-release-x64.exe|12535808|582d30715a94c983f346d2bd88312be96268e8137f7e508a440cd0e2aabbc768|
|AAROGEN-0.4.8-TEST-ONLY-release-x64.msi|4882432|d3cecccd54987afc64d93cb08d32706effb4d76d53f49d3736c1f04abd10f5ec|
|AAROGEN-GATEWAY-RELEASE-001-TEST-ONLY.pyz|22827|2d904857e18c527882fd2bd8cf23ef06be4d4f934286264d20750d4e8ee82df7|
|AAROGEN-Next-0.1.0-TEST-ONLY.zip|22069857|5d50ab4cd228d3d6d54404d7593cc2f40e6109acc2f9aab5d9fc9ee8516e2f42|
|AAROGEN-Vite-0.1.0-TEST-ONLY.zip|836172|bfff806ff30d1f862eb246091f2789f880d736c4d887ef6424c8e3bb99594f94|
|AAROGEN-Next-0.1.0-QA-FINAL-001-TEST-ONLY.zip|22074469|7f176c18cf3ef95cfc1b86116ce30f26b3d2f2a5c598cdf0bf9461476ecfe4e1|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-FINAL-TEST-ONLY.zip|836741|e2c635d25d1c12253f0b15d290e0fd10489dd2dec5f7c28783cdec645fcd6eab|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-LAB-R3-TEST-ONLY.zip|850882|046d0ce1f69a101dccf549bd52eabbc412174d14c206573da964b45ffe0464af|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-R2-TEST-ONLY.zip|837781|6137d301df7e365f687125bd21fd1c9b6f21926a9d72c4b92d8676a7b5777cf5|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-R3-TEST-ONLY.zip|837781|1be564323ee514c73dc4cd419b41d1601229f9a5224cba9c42e5f5dfd3812567|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-TEST-ONLY.zip|837762|7d6bbd9aac0d5fd642d3364f812025c1ada7cc7289c9be72302d4c5c8f2229f7|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-R2-TEST-ONLY.zip|837785|2efff4e85a397a296f3c50cd9fcb2db90a88bfdcf06012e07cc1fc3a9efa77fc|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-R3-TEST-ONLY.zip|837785|1440b9fff8c45d38ed3b8b35a5cf7fb78c3de4af062dda79a5c9eb953fca567e|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-TEST-ONLY.zip|837765|bde679c06f0bf1fd0bd845b851ccc0495c4ca29daebb1e58d0ec78f9fdf24ee5|
|AAROGEN-Vite-0.1.0-QA-FINAL-001-TEST-ONLY.zip|836727|81d9c620c374f8cbf7a3fc4a2c99bd4442856e36d17b115b84e6e2800989147c|
|AAROGEN-Vite-0.1.0-PERFORMANCE-001-LAB-TEST-ONLY.zip|860042|1997854269a73d3c0c3bb990d88e288c19ab14ffc80bcda99f9aec745dfe60db|
|AAROGEN-Vite-0.1.0-PERFORMANCE-001-PHR-TEST-ONLY.zip|846705|b3e41ac9e8ecb9e0c77359909dd0dc84c7c5b75070b0dbcf08cef11a2edf19ea|
|AAROGEN-Vite-0.1.0-PERFORMANCE-001-STANDARD-TEST-ONLY.zip|846690|224c9bbfcca9997665c7dfbea5d3fd86388b1b8fd2e7a5a67aa824d93980af44|
