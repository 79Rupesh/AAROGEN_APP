# AAROGEN FINANCE-001 BILLING

- Preserves existing `lab_invoices`, `lab_payments`, `lab_invoice_voids`, and `lab_expenses` (`billing.py`).
- Server computes `due_minor = to_minor_units(subtotal - discount + tax) - to_minor_units(paid)` and rejects cancelled/fully-paid invoices.
- Verified receipt endpoint (`GET /api/v1/finance/invoices/{id}/receipt`) refuses unverified/unpaid invoices (`409`).
