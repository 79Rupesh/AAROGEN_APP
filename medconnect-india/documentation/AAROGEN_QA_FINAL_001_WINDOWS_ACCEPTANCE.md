# QA-FINAL-001 · Windows acceptance

**PARTIAL · TEST ONLY.** Installed desktop 0.4.8 under `D:/AarogenDev/hp-local/na01-test-install/aarogen-desktop.exe`. Verified SHA-256 before invoking the client `0199afb882e1bf4ae6a6f18b3dced49088c8308b5f27eade0631df9fac41e12a`. The existing installer and installed copy were retained. The QA delta did not change desktop application source.

| Evidence | Scope and outcome |
|---|---|
| dtest, dweb, drust, dlint | Five frontend tests and ten Rust tests passed. The frontend build and locked Clippy with warnings denied completed. |
| gui | Three passing cases on the installed workstation, including role and site restrictions, inbox, logout and revoked session, offline behavior, finance decisions with separate actors. Six laboratory roles were used. |
| combo | Chromium, Android, the synthetic gateway and the Windows application shared a loopback fixture. The test checked order identity, barcode and virtual print state, payment handling, reviewed samples and a refusal to use stale V1 after replacement. |
| operations | Exit 0 in 263 s with the installed TEST ONLY application. Inventory, finance, visit handoff, receipt, duplicate scan controls, QC policy access, scoped dispatch, pathologist cases and change lists, and denial of signing were exercised. The changes and cases tables were empty in the list assertion. Amendment approval and V2 signing were separate browser checks. |

The panel breakdown in the matrix distinguishes role entry from mutations. See apps/desktop/src/main.tsx, apps/desktop/src/operations.tsx, apps/desktop/src-tauri/src, backend/tests/lab002_browser.py and the desktop browser drivers. The test used local services on this machine. It does not establish the behavior of an independent workstation or a production certificate chain.

## Remaining work

Retest on an authorized independent clean Windows machine with a standard user, update, uninstall, interrupted network, forced revocation, expired grants, multiple monitors, keyboard, Narrator and Hindi. Check encrypted user storage, OS protection, real peripherals and signed installer lifecycle independently. No production activation, real printing or release credential was requested or performed.
