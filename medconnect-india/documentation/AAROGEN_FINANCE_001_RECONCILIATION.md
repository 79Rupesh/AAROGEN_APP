# AAROGEN FINANCE-001 RECONCILIATION

- `POST /api/v1/finance/laboratories/{lab_id}/settlements/import` matches imported `provider_tx_ref` lines against captured `finance_payment_orders`.
- Flags `MISSING_INTERNAL`, `AMOUNT_MISMATCH`, and `DISCREPANCY` batch status; supports authorized resolution via `POST .../settlements/items/{item_id}/resolve`.
- Never fabricates bank balances or initiates real bank payouts.
