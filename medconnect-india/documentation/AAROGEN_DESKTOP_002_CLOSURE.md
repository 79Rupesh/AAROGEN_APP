# DESKTOP-002 | Closure & Verification | 13 December 2026

Version: `0.2.0` (`in.aarogen.desktop.test`)  
Verdict (Software & Windows Packaging): **VERIFIED WITH LIMITATIONS**  
Production Readiness: **BLOCKED**

## 1. Implemented DESKTOP-002 Workflows
- **Rust IPC (`apps/desktop/src-tauri/src/commands.rs`):** Added strictly allowlisted, `#[serde(deny_unknown_fields)]`, role-gated & UUID-validated commands for:
  - `CheckIn`, `CreateInvoice`, `RecordPayment`, `CancelBooking` (`RECEPTIONIST`)
  - `VoidInvoice` (`BRANCH_ADMIN`, mandatory reason `>= 5` chars)
  - `CollectSample`, `CollectionAddress` (`PHLEBOTOMIST` / `RECEPTIONIST`)
  - `ReceiveSample`, `EnterResult`, `ReviewResults`, `QcPolicies`, `QcRun` (`TECHNICIAN`)
  - `Inventory`, `InventoryConsume` (`OWNER` / `BRANCH_ADMIN` / `TECHNICIAN`)
  - `CorrectionList`, `CorrectionCreate` (`PATHOLOGIST` / `BRANCH_ADMIN`)
  - `WorkstationStatus` (enforces `native_signing_allowed: false`, `BROWSER_WORKSTATION_REQUIRED`)
  - `PrintAllowlist` (allowlisted `INVOICE|RECEIPT|LABEL|BARCODE|REPORT`, zero shell execution)
- **Desktop UI (`apps/desktop/src/main.tsx`, `localization.ts`):** Added role-scoped operational panels for Receptionist, Branch Admin, Phlebotomist, Technician, and Pathologist (English & Hindi), preserving `allow-dispatch`/`allow-lock` capabilities, strict CSP, DPAPI + ephemeral HMAC `Vault`, and 300s idle lock.

## 2. Build, Installer & Test Results
- `cargo test --offline --features custom-protocol`: **Exit `0`** (`6 passed, 0 failed`)
- `cargo clippy --offline --features custom-protocol -- -D warnings`: **Exit `0`**
- `npm run build` (`tsc --noEmit && vite build`): **Exit `0`** (`1586` modules)
- `npm test` (`vitest run`): **Exit `0`** (`5 passed (5)`)
- **Artifacts (`apps/desktop/build/verified/`):**
  - `AAROGEN-DESKTOP-002.exe`: `17,606,144` bytes, SHA-256 `11D34C77CAF1B52FED63F8C9349967360A4E2BCC88614EDF3EAD3780943817D9` (unsigned TEST ONLY)
  - `AAROGEN-DESKTOP-002-setup.exe`: `4,309,341` bytes, SHA-256 `5479B250957578C64DAEBE4D150AD4016BE38B51778C4341AB976FC4866BF82B` (unsigned TEST ONLY)
  - Silent per-user install (`/S /D=D:\AarogenDev\install-test-002`) and silent uninstall (`/S`) verified (`Test-Path` after uninstall = `False`).
- `scripts/test_export_clean_source.py`: **Exit `0`** (`3 passed`); `scripts/export_clean_source.py`: **Exit `0`** (`1364` entries, `5.85 MB`, `ZIP testzip() integrity check: PASS`).
- **Remaining Blockers:** Physical Android device, physical barcode/analyzer/printer hardware (`GATEWAY-002`), live Windows WebView2 interactive E2E of all new DESKTOP-002 forms, Authenticode signing, hosted SAST/DAST, and production infrastructure/SOP approvals.
