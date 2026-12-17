# AAROGEN ADMIN-001 FINANCE

- `GET /api/v1/admin/finance/overview` (`FINANCE_OVERSIGHT` capability): Returns read-only aggregate `active_laboratories`, `total_captured_minor`, `total_refunded_minor`, `pending_refunds`, and `discrepancy_batches`.
- Platform admins cannot edit ledger balances, delete posted entries, approve laboratory refunds arbitrarily, or initiate bank payouts.
