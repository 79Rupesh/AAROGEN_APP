# PERFORMANCE-001 | Windows Tauri 0.4.8

**PARTIAL · TEST ONLY.** Preserved the existing release x64 executable (12,535,808 bytes), NSIS setup (3,551,786) and MSI (4,882,432). Before and current sizes are equal. These are unsigned test artifacts. The previous MSI validation was limited to metadata. No Rust application, embedding configuration, installer, OS trust or credential storage change was made.

The baseline in the QA-FINAL-001 installed-application log measured 13 heterogeneous operations, median 294 ms and p95 977 ms. The single interactive login sample was 1,105 ms. Four main-process samples had median RSS 35,907,584 bytes and WebView child-process sums 411,588,608 bytes. The child sum can double count shared pages. This is insufficient to claim a memory leak, steady-state footprint or improved startup.

The installed TEST ONLY target is D:/AarogenDev/hp-local/na01-test-install/aarogen-desktop.exe. Match SHA-256 0199afb882e1bf4ae6a6f18b3dced49088c8308b5f27eade0631df9fac41e12a before use. Run backend/tests/desktop001_acceptance.py only through the disposable LAB-002 harness, with NATIVE_ACCEPTANCE_001, AAROGEN_DESKTOP001_ONLY and BIFIX_HTTPS enabled for the local session. See the test ledger for source, Rust and installed GUI runs.

## Current installed rerun

Three login and MFA operations took 554, 587 and 556 ms. Their median was 556 ms. This is a separate operation from process launch and the initial window becoming visible.

The five desktop UI tests, ten Rust tests and three installed acceptance cases passed. The same installed test build produced 13 sampled operations with median 277 ms and p95 966 ms, one 995 ms interactive sample and two login UI upper-bound samples with median 2,392 ms. Main-process RSS across four samples had median 38,062,080 bytes and maximum 43,798,528. The child-process RSS sums had median 418,330,624 bytes and maximum 438,366,208. The earlier 294 ms operation median and current 277 ms describe the same unchanged binary on different runs. The memory samples increased and the single interaction cannot establish a speedup.

Repeat with an isolated interactive Windows host for launch-to-interactivity, per-role workspace latencies, idle and peak private memory, CPU, PDF rendering, offline interruption, restart, sleep/resume, sustained navigation and WebView process disposal. Preserve local storage protections and signed-report checks. No installed version was replaced.
