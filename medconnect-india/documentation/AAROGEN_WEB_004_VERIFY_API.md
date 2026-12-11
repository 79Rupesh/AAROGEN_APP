# AAROGEN — WEB-004-VERIFY API Contract Verification

All 6 defects identified during independent schema comparison were fixed and verified in `web004VerifySecurity.test.tsx`:

| Endpoint | Backend Contract | Verified Frontend Payload / Handling |
| --- | --- | --- |
| `POST /{id}/results/review` | `ResultReviewRequest { result_ids: UUID[] }` | `{ result_ids: [resultId] }` |
| `POST /{id}/results/verify` | `ResultVerifyRequest { result_ids: UUID[] }` | `{ result_ids: [resultId] }` |
| `POST /{id}/qc/runs` | `QCRunCreate { qc_lot_id, observed_value }` | `{ qc_lot_id, observed_value }` |
| `GET /{id}/orders/{orderId}/recipient` | `{"public_key": str}` | `{ public_key }` |
| `GET /{id}/orders/{orderId}/verified-pdf` | Raw `application/pdf` binary | `fetch` + `arrayBuffer()` |
| `POST /billing/invoices/{id}/payments` | `ReceivePayment { request_id, amount, mode }` | `{ request_id: UUID, amount, mode }` |
| `GET /laboratories/{id}/billing` | `invoices[]` with `total`, `paid`, `due`, `cancellation_reason` | Normalized `paid ?? paid_amount`, `total ?? total_amount`, `VOIDED` on `cancellation_reason` |
