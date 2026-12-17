# AAROGEN — FINANCE-001-FINAL Test Report

**Status:** VERIFIED WITH LIMITATIONS (Synthetic & Isolated Sandbox; Live Payment Gateways BLOCKED)

## Executed Checks
1. **Android (`apps/android`):**
   - `flutter.bat analyze --no-pub`: `No issues found!`
   - `flutter.bat test --no-pub --concurrency=1 test/finance001_test.dart`: `1 passed` (exit `0`)
   - Full `flutter.bat test --no-pub --concurrency=1`: `82 passed, 2 skipped` (`live_account_test.dart`, `live_contract_test.dart`, exit `0`)
2. **Windows Desktop (`apps/desktop`):**
   - `npm.cmd run typecheck`: exit `0`
   - `npm.cmd test`: `5 passed` (`tests/desktop.test.ts`, exit `0`)
   - `cargo test --offline`: `9 passed, 0 failed` (including `commands::tests::finance_ledger_role_restriction` and `desktop002_validation_and_print_allowlist`, exit `0`)
   - `cargo clippy --offline -- -D warnings`: exit `0`
3. **Web Frontend (`frontend-vite`):**
   - `npm.cmd run typecheck`: exit `0`
   - `npm.cmd run lint`: exit `0`
   - `npm.cmd test`: `17 files, 69 passed` (including `src/test/financeAdmin001.test.tsx`, exit `0`)
4. **Backend Integration (`run_parity.py --backend-integration`):**
   - `47 passed, 2 skipped` (`Approved portable Nginx path required`, `No local redis-server binary`) on disposable PostgreSQL 18.4 (`0031_admin_001`).
