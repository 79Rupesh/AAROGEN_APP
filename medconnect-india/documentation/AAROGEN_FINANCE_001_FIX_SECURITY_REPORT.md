# AAROGEN FINANCE-001-FIX SECURITY REPORT

- **Static Security (`ruff --select S`):** All checks passed.
- **Database Isolation:** `FORCE ROW LEVEL SECURITY` on all 6 `0030_finance_001` tables; `SELECT, INSERT` only on `finance_payment_events` and `finance_ledger_entries`; `CHECK (approved_by IS NULL OR approved_by <> requested_by)` on `finance_refund_requests`.
- **Webhook & Concurrency:** Raw-byte HMAC-SHA256, `120s` freshness, `16384`-byte limit, `UNIQUE(provider, provider_event_id)` durable deduplication, `FOR UPDATE` row locking.
- **Production Exclusion:** `SyntheticPaymentGateway` raises `RuntimeError` when `ENVIRONMENT == "production"`.
