# AAROGEN BACKEND-001 — Root Cause Analysis

## Observed Failure

`python -u test/run_parity.py --branch-review` executed `alembic upgrade head` and failed with:

```text
KeyError: '0010_doctor_keys_and_reencrypted_capsules'
```

## Exact Root Cause

1. `backend/alembic/versions/0010_doctor_keys_and_reencrypted_capsules.py` has filename stem `0010_doctor_keys_and_reencrypted_capsules`, but declares its internal Alembic revision identifier as:
   ```python
   revision = '0010_doctor_key_rewrapping'
   down_revision = '0009_doctor_consent_lifecycle'
   ```
2. `backend/alembic/versions/0011_sync_model_columns.py` (created `2026-12-08 13:55:00`) declared:
   ```python
   revision: str = "0011_sync_model_columns"
   down_revision: Union[str, Sequence[str], None] = "0010_doctor_keys_and_reencrypted_capsules"
   ```
   It mistakenly referenced the **filename stem** of migration `0010` instead of its `revision` identifier (`0010_doctor_key_rewrapping`).
3. Meanwhile, the canonical 19-revision linear chain had already continued from `0010_doctor_key_rewrapping` → `0011_portal_account` → ... → `0019_numeric_health_ids`.
4. `run_parity.py --vault002` passed earlier because it uses `backend/tests/auth004_migrate.py`, which explicitly walks backwards from `head = "0019_numeric_health_ids"` and ignores revisions outside that ancestry (`Outside lineage: ['0011_sync_model_columns']`). In contrast, `run_parity.py --branch-review` invokes standard `alembic upgrade head`, which loads all 20 files in `alembic/versions/` and fails immediately when resolving `0010_doctor_keys_and_reencrypted_capsules`.

## Column Overlap Verification

All 12 `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` statements in `0011_sync_model_columns.py` were inspected:

- `users.account_type`, `users.profile_encrypted`, `diagnostic_reports.encrypted_payload`: already added by `0011_portal_account.py`.
- `consent_grants.clinical_access`: already added by `0012_clinical_entries.py`.
- `test_orders.booked_items`: already added by `0013_lab_finance.py`.
- `samples.replaces_sample_id`: already added by `0014_sample_recollection.py`.
- `test_catalog.component_codes`, `test_results.entry_remark`, `test_results.profile_code`, `test_results.applied_range`: already added by `0016_catalog_profiles.py`.
- `global_patients.legacy_patient_id`: already added by `0019_numeric_health_ids.py`.
- `ip_rate_limits.created_at`: uniquely ensured by `0011_sync_model_columns.py`.
