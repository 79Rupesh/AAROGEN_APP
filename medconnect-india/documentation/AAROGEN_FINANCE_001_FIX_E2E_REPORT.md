# AAROGEN FINANCE-001-FIX E2E REPORT

Date: 2026-12-15 · Database: Disposable PostgreSQL 18.4 (`0031_admin_001`) · Live Payments: **BLOCKED**

- **Backend E2E (`test_finance_001.py`):** Verified server-authoritative booking invoice (`400.00` INR), wrong-patient `403`, `PENDING` verification, raw-byte HMAC webhook (`401` on invalid/expired, `duplicate: True` on replay), `PAID` receipt, excessive refund `422`, self-approval `403`, Lab Admin partial refund (`150.00` INR), balanced double-entry ledger (`55000 == 55000` paise), Receptionist ledger `403`, settlement discrepancy detection (`DISCREPANCY`), and cross-lab `403`.
- **Web Financial UI (`financeAdmin001.test.tsx`):** Verified `PatientBillingPage` (invoice list, server due, `TEST ONLY Pay` checkout) and `LabFinancePage` (financial summary & immutable ledger).
- **Android (`0.9.2+11`) & Desktop (`0.3.1`):** Existing booking and reception billing preserved; new `FINANCE-001` synthetic checkout/refund screens remain **PARTIAL** on native clients.
