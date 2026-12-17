# AAROGEN FINANCE-001 AUDIT

Date: 2026-12-15 · Production: **BLOCKED**

| Capability | Existing Implementation | Classification | Notes |
| --- | --- | --- | --- |
| Invoice Issuance & Voiding | `backend/app/api/v1/billing.py`, `0013_lab_finance`, `0017_invoice_cancellation` | **VERIFIED** | Preserves price snapshots, unpaid-only voiding with reason |
| Manual Payment Recording | `POST /laboratories/{id}/billing/invoices/{id}/payments` (`lab_payments`) | **VERIFIED** | `UNIQUE(invoice_id, request_id)` |
| Server-Authoritative Payment Orders | `backend/app/api/v1/finance.py`, `0030_finance_001` (`finance_payment_orders`) | **VERIFIED** (synthetic) | Integer minor units (`paise`), server-calculated due amount |
| Durable Webhook Verification | `POST /api/v1/finance/webhooks/synthetic`, `finance_payment_events` | **VERIFIED** (synthetic) | Raw-byte HMAC-SHA256, 120s window, `UNIQUE(provider, provider_event_id)` |
| Controlled Refunds & Segregation | `finance_refund_requests`, `execute_refund_approval` | **VERIFIED** (synthetic) | `approved_by <> requested_by` DB + service enforcement |
| Double-Entry Financial Ledger | `finance_ledger_entries`, `post_balanced_journal` | **VERIFIED** | Immutable `SELECT, INSERT` only, balanced `debits == credits` |
| Settlement Reconciliation | `finance_settlement_batches`, `finance_settlement_items` | **VERIFIED** (synthetic) | Matches `provider_tx_ref`, flags `MISSING_INTERNAL` / `AMOUNT_MISMATCH` |
| Live Payment Gateway | None enrolled | **BLOCKED** | Requires merchant KYC, credentials, and explicit authorization |
