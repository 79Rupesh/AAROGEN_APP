# AAROGEN — FINANCE-001-FINAL Build Report

**Status:** VERIFIED WITH LIMITATIONS (Sandbox / TEST ONLY; Live Payment Providers & Production BLOCKED)
**Date:** 2026-12-15

## 1. Android Build (`0.10.0+12`)
- **Artifact:** `apps/android/build/verified/AAROGEN-SECURITY-002-debug.apk` (also archived at `D:\AarogenDev\hp-local\artifacts\AAROGEN-SECURITY-002-debug.apk`)
- **Package / Version:** `com.aarogen.health`, `versionName='0.10.0'`, `versionCode='12'`, `targetSdkVersion='36'`
- **Size:** `102,930,246` bytes (~98.16 MiB)
- **SHA-256:** `89D1F5D4BA9EBA1EBF6A606DF425D38688F1466934A9CC19F5196134C8608852`
- **Signing:** Debug v2 scheme verified via `apksigner` (`Verified using v2 scheme (APK Signature Scheme v2): true`)
- **Financial Implementation:** `apps/android/lib/features/patient/finance_screen.dart` (`PatientInvoice`, `VerifiedReceipt`, `FinanceRepository`, `PatientFinanceView`) wired into `apps/android/lib/features/patient/patient_dashboard.dart` (`Billing & Receipts`).

## 2. Windows Desktop Build (`0.4.0`)
- **Artifacts:**
  - `apps/desktop/build/verified/AAROGEN-SECURITY-002-DESKTOP.exe` (`17,829,888` bytes, SHA-256 `452FFE36575EA702E6D182D1557B606D344408F55D936550781EC551D4632CC7`)
  - `apps/desktop/build/verified/AAROGEN-SECURITY-002-DESKTOP-setup.exe` (`4,344,984` bytes, SHA-256 `56E97BE61E9BF3DA8FE46090655DC9DB98CC3754F49046BDCA8A2304BF05C3E8`)
  - Archived in `D:\AarogenDev\hp-local\artifacts\`
- **Signing:** Unsigned `TEST ONLY` build (`productName: "AAROGEN Desktop Test"`, `version: "0.4.0"`).
- **Financial Implementation:** `FinanceSummary` (`OWNER`, `BRANCH_ADMIN`, `RECEPTIONIST` -> `/finance/laboratories/{lab}/summary`) and `FinanceLedger` (`OWNER`, `BRANCH_ADMIN` only -> `/finance/laboratories/{lab}/ledger`; `RECEPTIONIST` denied) in `apps/desktop/src-tauri/src/commands.rs` and `apps/desktop/src/operations.tsx`.

## 3. Web Frontend Build
- `frontend-vite`: `tsc -b && vite build` passed (`dist/assets/index-YxHq_rM-.js`, exit `0`), including `PatientBillingPage.tsx` and `LabFinancePage.tsx`.
