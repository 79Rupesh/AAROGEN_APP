# AAROGEN DESKTOP HTTPS ACCEPTANCE

15 December 2026 · TEST ONLY · Production BLOCKED

## Native client and installer

`apps/desktop/src-tauri/src/api.rs` implements a gated fixed staging origin. The rehearsal uses https://127.0.0.1:18443, a scoped test CA and certificate verification. Local HTTP remains a distinct test mode. Redirects are disallowed. Rust owns requests and credential storage. Browser-only signing and restricted IPC remain in force. `backend/tests/desktop001_acceptance.py` launches the installed binary and attaches Playwright to its own WebView2 child on loopback. `frontend/e2e/desktop002.mjs` drives the controls.

| File under apps/desktop/build/verified | Version | PE machine | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| AAROGEN-BACKEND-INTEGRATION-001-FIX-DESKTOP.exe | 0.3.1 | 8664 x64 | 17780224 | 7d84b478b289319c553acf0ca408879393e18f5342e4ddc43fd356c0a25779e7 |
| AAROGEN-BACKEND-INTEGRATION-001-FIX-DESKTOP-setup.exe | 0.3.1 | 014C NSIS launcher with x64 payload | 4347138 | 02ce89a147efb90c329105a238d947b1c44440e349f2c0d4f95fe147a7fb3780 |

Both are **unsigned debug** builds. NSIS /S installed under `D:\AarogenDev\bifix\install-test` after checking that the directory, application process and HKCU uninstall entry were absent. Installer exit 0. HKCU reported 0.3.1. The packaged program and loose executable had the same length with three differing bytes. The hashes above refer to the preserved files.

The HTTPS2 repeat reached WebView2 in 1564 ms with the login UI visible within 3434 ms. Receptionist login, a rejected invalid card, valid QR and virtual label, cancellation, invoice and receipt passed. The next wait failed at a shared helper, leaving nine tests passed and one failed. The harness now waits for settings completion before signing out and logs the missing control. These measurements are from one run, with no cold-start guarantee.

The [E2E ledger](AAROGEN_BACKEND_INTEGRATION_001_FIX_E2E_REPORT.md) distinguishes observed role transitions from remaining checks. No physical printer, native signing, production codesigning or public rollout was attempted.

The installed binary used in the tests has SHA-256 f2d131d122f4aa71c75f6fa1b409acf539b946a2911a6f0006be866dab25b880. HTTPS3 completed both staff sessions and the gateway review. A retained WebView child caused a cleanup assertion. Teardown now checks the child process name, captured parent relationship and unique temporary user-data directory before closing any remaining renderer. HTTPS4 completed desktop shutdown, V1 and V2. Its later failure was in PostgreSQL restore validation.

## 15 December retests

One repeat did not display the print preview and the host exited during process enumeration. The cleanup now handles that exact process disappearance. Each virtual document is logged by type and the driver waits for the previous preview to detach. The next run confirmed all four previews and both login roles, then encountered HTTP 429 at sample receipt. The desktop API maps this status to the observed limit message. This alone does not identify which upstream returned it. All participants use one loopback peer. The test now waits for the current synthetic booking window to end before beginning the Windows group. Neither the Nginx nor the application limits changed. The test does not resubmit a failed write.

Waiting for the booking window alone still yielded a 429 on login in window15. Paced synthetic user actions and virtual printer decisions were added to frontend/e2e/desktop002.mjs. During combined15 the installed app started WebView2 in 1236 ms and the login UI was visible within 1793 ms. The receptionist logged in, selected the exact Android reservation, completed intake, collection, invoice and payment, confirmed PAID and signed out. A single local sample does not establish a performance guarantee.

The coordinated and unfiltered runs both passed the Windows gateway phase including the technician review with limits enabled. After both tests, the isolated 0.3.1 HKCU registration and installed binary digest were verified. Running its registered uninstall.exe /S returned 0 and both registration and installed host were absent afterward. The loose EXE and setup were rehashed on D and matched the table above. The only Windows installation removed here was the temporary test client.
