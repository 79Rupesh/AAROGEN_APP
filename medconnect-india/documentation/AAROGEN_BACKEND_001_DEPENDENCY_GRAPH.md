# AAROGEN BACKEND-001 — Migration Dependency Graph

Verified with `alembic heads`, `alembic branches`, and `alembic history` (exit code `0`):

```text
<base>
  └── 0001_initial
        └── 0002_auth_rls
              └── 0003_clinical_core_rls
                    └── 0004_qc_and_westgard_rls
                          └── 0005_phase5_patient_identity
                                └── 0006_recycled_sim_rate_limit
                                      └── 0007_critical_sec_remediation
                                            └── 0008_pathologist_signing_keys
                                                  └── 0009_doctor_consent_lifecycle
                                                        └── 0010_doctor_key_rewrapping
                                                              └── 0011_portal_account
                                                                    └── 0012_clinical_entries
                                                                          └── 0013_lab_finance
                                                                                └── 0014_sample_recollection
                                                                                      └── 0015_expenses
                                                                                            └── 0016_catalog_profiles
                                                                                                  └── 0017_invoice_cancellation
                                                                                                        └── 0018_audit_inbox_indexes
                                                                                                              └── 0019_numeric_health_ids
                                                                                                                    └── 0011_sync_model_columns (head)
```

- **Total revisions:** 20
- **Heads:** 1 (`0011_sync_model_columns`)
- **Branches:** 0
- **Broken references:** 0
