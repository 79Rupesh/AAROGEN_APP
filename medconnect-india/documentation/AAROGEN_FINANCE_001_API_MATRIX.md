# AAROGEN FINANCE-001 API MATRIX

| Method & Path | Auth / Permission | Purpose |
| --- | --- | --- |
| `POST /api/v1/finance/invoices/{invoice_id}/payment-orders` | Patient owner | Server-authoritative payment order creation |
| `POST /api/v1/finance/payment-orders/{order_id}/verify` | Patient owner | Backend payment verification & capture |
| `POST /api/v1/finance/webhooks/synthetic` | Raw-byte HMAC + `120s` TS | Durable deduplicated payment webhook |
| `POST /api/v1/finance/invoices/{invoice_id}/refunds` | `CREATE_ORDER` | Controlled refund request (`<= captured`) |
| `POST /api/v1/finance/refunds/{refund_id}/review` | `MANAGE_ORDER` | Reviewer decision (`UNDER_REVIEW` / `REJECTED`) |
| `POST /api/v1/finance/refunds/{refund_id}/approve` | `MANAGE_STAFF` + `approved_by != requested_by` | Refund approval, gateway execution & reversal journal |
| `GET /api/v1/finance/laboratories/{lab_id}/ledger` | `MANAGE_ORDER` | Immutable double-entry journal entries |
| `POST /api/v1/finance/laboratories/{lab_id}/settlements/import` | `MANAGE_STAFF` | Synthetic settlement batch import & matching |
| `POST /api/v1/finance/laboratories/{lab_id}/settlements/items/{item_id}/resolve` | `MANAGE_STAFF` | Discrepancy resolution |
| `GET /api/v1/finance/laboratories/{lab_id}/summary` | `CREATE_ORDER` | Gross billed, captured, refunded & net collections |
| `GET /api/v1/finance/invoices/{invoice_id}/receipt` | Patient owner | Authoritative receipt (only after confirmed payment) |
