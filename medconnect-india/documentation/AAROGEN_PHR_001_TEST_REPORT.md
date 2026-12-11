# AAROGEN PHR-001 — Test Report

**Test Environment:** Isolated PostgreSQL 18.4 (`127.0.0.1:5433/medconnect_db`, schema `phr_sandbox`, restricted role `medconnect_app_user`).

## Executed Checks & Exact Results
- `python -m pytest tests/test_phr_001.py -v`: **1 passed, 0 failed** (`1.97s`), verifying:
  - PostgreSQL `ENABLE` + `FORCE ROW LEVEL SECURITY` on all 5 `PHR_RLS_TABLES` and `rolsuper=False, rolbypassrls=False`.
  - 14-digit `PatientIDService.generate_permanent_patient_id()` compatibility.
  - Upload validation (invalid PDF magic bytes -> `422`, EICAR malware -> `422`, valid PDF -> `201` with `UNVERIFIED` status).
  - Cross-patient download denial (`403`), authorized download byte-for-byte match, and short-lived download token binding.
  - Lab report linking: unreleased/draft report rejected (`409`), unauthorized user rejected (`403`), released signed report linked (`201`, `VERIFIED`).
  - Doctor record creation (`403` without consent, `201` with consent), non-destructive amendment (`version_number == 2`), and immediate denial (`403`) after consent revocation.
  - Timeline pagination (`limit=2, offset=0`), access history retrieval, and `pool_size=1` connection pool context cleanup (`0` rows without `app.current_patient_id`).
- `python -m ruff check --ignore E712 app/phr tests/test_phr_001.py`: **All checks passed!**
- `python -m mypy app/phr --ignore-missing-imports --follow-imports=silent`: **Success: no issues found in 4 source files**.
