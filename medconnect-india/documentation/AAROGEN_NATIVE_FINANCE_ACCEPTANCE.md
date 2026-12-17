# AAROGEN — Native Finance Acceptance

| Surface | Evidence Type | Observed Result | Verdict |
|---|---|---|---|
| **Android (`0.10.0+12`)** | Static & Widget/HTTP Contract (`finance001_test.dart`, `flutter analyze`) | `0` analyzer issues; `1/1` financial widget test + `82 passed, 2 skipped` full suite. | `VERIFIED WITH LIMITATIONS` |
| **Android Emulator Launch** | `Medium_Phone_API_37.0` (`AAROGEN-SECURITY-002-debug.apk`) | Streamed install succeeded; launched `com.aarogen.health/.MainActivity` (`APP_PID=2469`), `0` fatal exceptions. Live backend checkout via emulator UI was not scripted separately. | `PARTIAL` (Physical device `NOT EXECUTED`) |
| **Windows Desktop (`0.4.0`)** | Rust IPC Unit & RBAC (`cargo test --offline`, `cargo clippy --offline -- -D warnings`, `vitest`) | `9/9` Rust tests (including `finance_ledger_role_restriction` denying `RECEPTIONIST`), `5/5` Vitest, `0` Clippy warnings; `AAROGEN-SECURITY-002-DESKTOP.exe` & `-setup.exe` built. Interactive GUI click-through on installed EXE not executed. | `VERIFIED WITH LIMITATIONS` |
| **Web Finance (`frontend-vite`)** | Chromium E2E (`run_admin001_chromium.py`) + Vitest (`financeAdmin001.test.tsx`) | Patient `/patient/billing` verified in Chromium; `LabFinancePage.tsx` updated with dual-control refunds & settlement reconciliation (`3/3` Vitest, `69/69` total). | `VERIFIED` |
| **Backend Finance API** | `run_parity.py --backend-integration` (`test_finance_001.py`) | Payment orders, idempotent verification, webhooks, controlled refunds, ledger, and settlement reconciliation pass on disposable PostgreSQL 18.4 (`48 passed, 1 skipped`). | `VERIFIED` (Live providers `BLOCKED`) |
