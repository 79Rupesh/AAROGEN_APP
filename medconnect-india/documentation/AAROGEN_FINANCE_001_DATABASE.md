# AAROGEN FINANCE-001 DATABASE

Migration `0030_finance_001` (`down_revision = "0029_gateway_002"`) adds six tenant-isolated tables under `FORCE ROW LEVEL SECURITY`:
1. `finance_payment_orders`: `UNIQUE(tenant_id, idempotency_key)`, `UNIQUE(provider, provider_order_ref)`, `amount_minor > 0`.
2. `finance_payment_events`: `UNIQUE(provider, provider_event_id)` for durable multi-worker & post-restart replay protection (`SELECT, INSERT` only).
3. `finance_refund_requests`: `CHECK (approved_by IS NULL OR approved_by <> requested_by)`, `UNIQUE(tenant_id, idempotency_key)`.
4. `finance_ledger_entries`: `CHECK ((debit_minor > 0 AND credit_minor = 0) OR (credit_minor > 0 AND debit_minor = 0))` (`SELECT, INSERT` only).
5. `finance_settlement_batches`: `UNIQUE(tenant_id, provider, batch_ref)`.
6. `finance_settlement_items`: Discrepancy queue (`MATCHED`, `MISSING_INTERNAL`, `MISSING_PROVIDER`, `AMOUNT_MISMATCH`, `UNMATCHED_REFUND`, `RESOLVED`).
