# DESKTOP-001 | VERIFIED WITH LIMITATIONS

The Windows application foundation is implemented under apps/desktop at 0.1.0. Two unsigned TEST ONLY artifacts and SHA256SUMS.txt are in apps/desktop/build/verified. The executable requires an explicit synthetic server port for authentication. Windows activation, public distribution, updates and clinical workflows remain BLOCKED. Installation was verified and the test installation was removed. No existing app, database, clinical policy, SDK, key or backup was replaced.

## Evidence index

- AUDIT and ARCHITECTURE cover repository reuse and app boundaries. TOOLCHAIN and INSTALLER_BUILD give paths, sizes, checksums, commands and package verification.
- AUTHENTICATION, WINDOWS_SECURITY and TAURI_CAPABILITIES describe identity, MFA, DPAPI plus ephemeral HMAC, constrained native permissions and known limits.
- API_MATRIX, WORKSPACES, WORKSTATION_POLICY and HARDWARE_BOUNDARY document authorized views and intentionally unavailable actions.
- TEST_REPORT and E2E_REPORT distinguish regression, direct API, simulated UI and native executable evidence. REMAINING_WORK records acceptance gaps.

Source changes include apps/desktop, backend-nest/test/run_parity.py, backend/tests/desktop001_acceptance.py, an optional synthetic test clock in backend/tests/session_helpers.py and backend/tests/lab002_acceptance.py, frontend/e2e/desktop001*.mjs, scripts/export_clean_source.py and scripts/test_export_clean_source.py. No FastAPI production route or migration changes. Android test-only changes include apps/android/integration_test/lab005_live.dart and scripts/android007_stability.py, android007_anr_history.py and android007_recreate.py. ANDROID-007-FIX is PARTIAL with four new ANRs in 23 forced-start trials. See its separate closure. All new evidence is summarized in AAROGEN_DEVELOPMENT_CHECKPOINT.md. Next recommended desktop work is DESKTOP-002, subject to the documented constraints.
