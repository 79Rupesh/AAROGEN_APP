# AAROGEN BACKEND-001 — Alembic Migration Audit

## Scope

Audited all migration configuration, version files, parity runners, and schema-ancestry verifiers in `medconnect-india/backend/`:

- `backend/alembic.ini` (`script_location = alembic`, `version_locations = alembic/versions`)
- `backend/alembic/env.py` (`settings.MIGRATION_DATABASE_URL`, `target_metadata = Base.metadata`)
- `backend/tests/auth004_migrate.py`
- `backend-nest/test/run_parity.py`
- All 20 Python migration files in `backend/alembic/versions/`

## Discovered Revisions (20 Files)

| File | Revision ID | `down_revision` | Status |
| --- | --- | --- | --- |
| `0001_initial_schema.py` | `0001_initial` | `None` | Applied baseline |
| `0002_auth_and_multitenant_rls.py` | `0002_auth_rls` | `0001_initial` | Applied baseline |
| `0003_clinical_core_and_rls.py` | `0003_clinical_core_rls` | `0002_auth_rls` | Applied baseline |
| `0004_qc_and_westgard_rls.py` | `0004_qc_and_westgard_rls` | `0003_clinical_core_rls` | Applied baseline |
| `0005_phase5_patient_identity.py` | `0005_phase5_patient_identity` | `0004_qc_and_westgard_rls` | Applied baseline |
| `0006_recycled_sim_and_distributed_rate_limiting.py` | `0006_recycled_sim_rate_limit` | `0005_phase5_patient_identity` | Applied baseline |
| `0007_critical_security_remediation.py` | `0007_critical_sec_remediation` | `0006_recycled_sim_rate_limit` | Applied baseline |
| `0008_pathologist_signing_keys.py` | `0008_pathologist_signing_keys` | `0007_critical_sec_remediation` | Applied baseline |
| `0009_doctor_portal_and_consent_lifecycle.py` | `0009_doctor_consent_lifecycle` | `0008_pathologist_signing_keys` | Applied baseline |
| `0010_doctor_keys_and_reencrypted_capsules.py` | `0010_doctor_key_rewrapping` | `0009_doctor_consent_lifecycle` | Applied baseline |
| `0011_portal_account.py` | `0011_portal_account` | `0010_doctor_key_rewrapping` | Applied baseline |
| `0012_clinical_entries.py` | `0012_clinical_entries` | `0011_portal_account` | Applied baseline |
| `0013_lab_finance.py` | `0013_lab_finance` | `0012_clinical_entries` | Applied baseline |
| `0014_sample_recollection.py` | `0014_sample_recollection` | `0013_lab_finance` | Applied baseline |
| `0015_expenses.py` | `0015_expenses` | `0014_sample_recollection` | Applied baseline |
| `0016_catalog_profiles.py` | `0016_catalog_profiles` | `0015_expenses` | Applied baseline |
| `0017_invoice_cancellation.py` | `0017_invoice_cancellation` | `0016_catalog_profiles` | Applied baseline |
| `0018_audit_inbox_indexes.py` | `0018_audit_inbox_indexes` | `0017_invoice_cancellation` | Applied baseline |
| `0019_numeric_health_ids.py` | `0019_numeric_health_ids` | `0018_audit_inbox_indexes` | Applied baseline |
| `0011_sync_model_columns.py` | `0011_sync_model_columns` | `0010_doctor_keys_and_reencrypted_capsules` (before fix) → `0019_numeric_health_ids` (repaired) | Repaired tip |

## Audit Findings

1. **Duplicate revision IDs:** None.
2. **Orphaned / broken file (pre-repair):** `0011_sync_model_columns.py` referenced a non-existent `down_revision` (`0010_doctor_keys_and_reencrypted_capsules`).
3. **Multiple heads (after repair):** None. Single head `0011_sync_model_columns`.
4. **Sandbox isolation:** `branch_sandbox`, `phr_sandbox`, and `vault_sandbox` schemas remain isolated in sandbox metadata/test runners and are not mounted into production Alembic migrations.
5. **Database role prerequisite:** `0002_auth_and_multitenant_rls.py` grants table permissions to `medconnect_app_user`; fresh disposable PostgreSQL instances must pre-create `medconnect_app_user` before running `alembic upgrade head` (already handled by `run_parity.py`).
