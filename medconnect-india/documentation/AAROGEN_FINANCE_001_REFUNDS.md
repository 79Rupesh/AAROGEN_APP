# AAROGEN FINANCE-001 REFUNDS

- Workflow: `REQUESTED` (`CREATE_ORDER`) -> `UNDER_REVIEW` / `REJECTED` (`MANAGE_ORDER`) -> `COMPLETED` (`MANAGE_STAFF`).
- Prevents excessive refunds (`422`), duplicate idempotency mismatches (`409`), and self-approval (`403` + DB constraint `CHECK (approved_by IS NULL OR approved_by <> requested_by)`).
- Posts balanced reversal journal entries and updates payment order status (`PARTIALLY_REFUNDED` / `REFUNDED`).
