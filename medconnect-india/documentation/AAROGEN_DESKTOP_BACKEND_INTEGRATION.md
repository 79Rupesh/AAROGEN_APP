# AAROGEN DESKTOP BACKEND INTEGRATION

- **Baseline Artifacts:** `apps/desktop/build/verified/AAROGEN-GATEWAY-002-DESKTOP.exe` and `AAROGEN-GATEWAY-002-DESKTOP-setup.exe` (`0.3.0`, unsigned `TEST ONLY`).
- **Integration Points:** `apps/desktop/src-tauri/src/api.rs` targets `http://127.0.0.1:<AAROGEN_TEST_PORT>/api/v1` with `no_proxy()`, `Policy::none()` redirects, `Zeroizing<String>` access tokens, and Windows DPAPI `Vault` refresh token storage.
- **Client Rebuild:** Not required; no desktop source modifications were needed for `BACKEND-INTEGRATION-001`.
