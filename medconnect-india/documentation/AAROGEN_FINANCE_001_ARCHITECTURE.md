# AAROGEN FINANCE-001 ARCHITECTURE

- **Authoritative Writer:** FastAPI (`backend/app/api/v1/billing.py`, `backend/app/api/v1/finance.py`).
- **Exact Money Arithmetic:** `to_minor_units(Decimal)` and `from_minor_units(int)` (`INR` paise, `ROUND_HALF_UP`, zero binary float arithmetic).
- **State Machine (`finance_gateway.py`):** `CREATED -> PENDING -> AUTHORIZED -> CAPTURED -> PARTIALLY_REFUNDED / REFUNDED` (terminal: `REFUNDED`, `FAILED`, `EXPIRED`, `CANCELLED`). Backward transitions rejected.
- **Immutability & RLS:** All six `0030_finance_001` tables enforce `FORCE ROW LEVEL SECURITY` with `tenant_access` policy (`app.current_tenant_id`); `finance_payment_events` and `finance_ledger_entries` grant `SELECT, INSERT` only.
