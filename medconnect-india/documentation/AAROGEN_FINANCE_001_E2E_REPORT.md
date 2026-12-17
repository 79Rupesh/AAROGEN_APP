# AAROGEN FINANCE-001 E2E REPORT

Verified in `backend/tests/test_finance_001.py` on disposable PostgreSQL 18.4 (`0030_finance_001`):
- **Scenario A (Payment):** Patient A books `CBC` (`450.50` INR) -> Receptionist issues invoice with `50.50` discount -> Server creates `40000`-paise (`400.00` INR) payment order -> Signed webhook captures once -> Verified `PAID` receipt issued.
- **Scenario B (Uncertain State):** `PENDING` verification leaves invoice unpaid; duplicate webhook returns `duplicate: True` without duplicate ledger entries.
- **Scenario C (Refund):** Excessive `500.00` refund rejected (`422`); `150.00` partial refund requested by Receptionist, self-approval blocked (`403`), approved by Lab Admin -> `COMPLETED` with balanced reversal journal (`55000 == 55000` paise).
- **Scenario D (Reconciliation):** Imported synthetic settlement batch with matched item (`392.00 + 8.00 = 400.00`) and missing internal tx (`100.00`) -> `status: DISCREPANCY`, `discrepancies: 1`.
