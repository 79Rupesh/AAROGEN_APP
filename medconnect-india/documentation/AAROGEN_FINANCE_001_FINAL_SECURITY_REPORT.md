# AAROGEN — FINANCE-001-FINAL Security Report

**Status:** VERIFIED WITH LIMITATIONS (Sandbox / Synthetic Only)

## Verified Controls
- **No Raw Card / UPI Secret Handling:** `apps/android/lib/features/patient/finance_screen.dart` and `frontend-vite` (`PatientBillingPage.tsx`) accept zero raw card numbers, CVV, or UPI PINs; all payment orders use server-generated `idempotency_key` and `/finance/invoices/{id}/payment-orders`.
- **Authoritative Server Totals & Receipts:** Totals, dues, and verified receipts (`VerifiedReceipt`) are computed and returned by FastAPI (`/patients/me/bills`, `/finance/invoices/{id}/receipt`).
- **Desktop Role Isolation:** `apps/desktop/src-tauri/src/commands.rs` restricts `FinanceLedger` to `OWNER` and `BRANCH_ADMIN`, denying `RECEPTIONIST` via server-verified role dispatch and Rust compile/unit guards (`finance_ledger_role_restriction`).
- **PostgreSQL Tenant & RLS Enforcement:** Verified under `medconnect_app_user` (`NOBYPASSRLS`) via `run_parity.py --backend-integration` (`47 passed, 2 skipped`).
- **Live Provider Boundary:** Real Razorpay/Cashfree/bank settlement adapters remain disabled (`BLOCKED`).
