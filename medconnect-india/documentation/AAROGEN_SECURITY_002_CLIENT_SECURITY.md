# AAROGEN — SECURITY-002 Client Security

- **Android (`apps/android`, `0.10.0+12`):**
  - `SecurityIntegrityPolicy` rejects debug-in-production and missing SPKI pins (`security_001_integrity_test.dart`).
  - `PinnedHttpClient` enforces real SPKI SHA-256 pins on live TLS (`security_001_fix_pinning_test.dart`).
  - `PatientFinanceView` (`finance_screen.dart`) handles server bills and verified receipts with zero card/UPI PIN inputs and duplicate-tap protection.
  - Full `flutter analyze` (0 issues) and `flutter test` (`82 passed, 2 skipped`) passed.
- **Windows Desktop (`apps/desktop`, `0.4.0`):**
  - Strict Tauri CSP (no `unsafe-inline`), DPAPI credential sealing, copy/cut/drag/contextmenu prevention, and `#[serde(deny_unknown_fields)]` allowlisted IPC (`commands.rs`).
  - `FinanceLedger` restricted to `OWNER`/`BRANCH_ADMIN`; `RECEPTIONIST` denied.
  - `cargo test --offline` (`9 passed`), `cargo clippy --offline -- -D warnings` (exit `0`), `vitest` (`5 passed`), `npm audit --omit=dev` (0 vulnerabilities).
- **Web (`frontend-vite` & `frontend`):**
  - HttpOnly cookie + CSRF + X25519/Ed25519/SHA-256 + Blob URL revocation on viewer close (`vitest` `69 passed`, `npm audit --omit=dev` 0 vulnerabilities on both `frontend-vite` and `frontend`).
