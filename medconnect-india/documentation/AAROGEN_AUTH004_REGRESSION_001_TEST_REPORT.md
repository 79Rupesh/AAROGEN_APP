# AAROGEN AUTH004-REGRESSION-001 — Test Report

All suites ran against disposable PostgreSQL 18.4 instances (`PG_BINDIR = D:\Program Files\PostgreSQL\18\bin`) after the final edit.

| Command | Exit Code | Results |
| --- | --- | --- |
| `python -u test/run_parity.py --auth004` | `0` | Full Python suite: `162 passed, 31 skipped, 7 warnings in 110.95s` (includes `test_branch_003_management.py`, `test_branch_002_*`, `test_critical_alert_security.py`); `auth004_clinical_diagnostic.py`: `1 passed, 4 warnings in 0.55s` (`Clinical control acknowledged=True, candidate acknowledged=True, candidate audit reference matches UUID=True, matches redactor=True`); NestJS parity: `32 passed, 0 failed` |
| `python -u test/run_parity.py --branch-review` | `0` | `alembic upgrade head` (`0020_branch_sandbox_schema`); `6 passed, 5 warnings in 11.16s` (`16` forced RLS tables, `17` policies) |
| `python -u test/run_parity.py --vault002` | `0` | `98 passed, 4 warnings in 188.06s`; `Public relation/column/ACL snapshot matched before and after VAULT-002.` |
