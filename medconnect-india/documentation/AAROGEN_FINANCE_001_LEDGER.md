# AAROGEN FINANCE-001 LEDGER

- `finance_ledger_entries` (`0030_finance_001`) enforces `SELECT, INSERT` only for `medconnect_app_user` (immutable posted records).
- `post_balanced_journal()` validates `sum(debit_minor) == sum(credit_minor) > 0` and strictly one non-zero side per line.
- E2E verified `total_debits == total_credits == 55000` paise (`40000` capture + `15000` partial refund).
