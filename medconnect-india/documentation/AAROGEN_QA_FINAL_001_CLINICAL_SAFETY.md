# QA-FINAL-001 · Clinical safety and data integrity

**PARTIAL · synthetic software evidence only. Release remains blocked.** The unchanged release gates require separate professional approval. No threshold, reference range, SOP, analyzer mapping or disposition from a fixture is approved for clinical use.

| Boundary | What was exercised | Evidence |
|---|---|---|
| Identity and consent | Invalid identity, shared mobile identities, QR changes, consent enforcement, revoked access, grant redemption and record ownership. Emergency access without verification fails closed. | test_phase5_patient_identity.py, test_critical_security_verification.py, test_vault_002_verify_concurrency.py, lab002_acceptance.py |
| State and custody | Cancelled booking cannot create clinical work. Failed identity, duplicate collection and receipt before handoff are denied. Assigned receipt proceeds after handoff. The same home order reaches encrypted release. | field, lab and gatewayagain |
| QC | Protected review without valid evidence, wrong site, failed and expired runs, missing levels, unauthorized approval, explicit warning policy, supersession, revoked binding and revoked authority. The test directly ages isolated evidence and seeds grants only inside the fixture. | test_named_bench_processing, test_field_custody, test_qc_policy_levels_warnings_intervals_and_supersession |
| Review and release | Existing hold, signature, role, revocation, audit failure and concurrent release assertions. No server status or actor was promoted to work around signing constraints. | verify_and_release and clinical005_acceptance.py |
| Version history | Amendment, withdrawal and identity incident scenarios distinguish original, replacement, withdrawn and held reports. Notices and access are checked against server state. | CLINICAL005, three passing cases |
| Sensitive storage | Outages, access checks, concurrent redemption and document changes during download, deletion retry, rollback on audit failure. | vault and tvault, 98 cases each including overlapping checks |
| Gateway | Synthetic transports, registration, queue state, isolation and printing workflows. A simulator does not qualify a real analyzer, serial link or printer. | gateway and gatewayagain |
| Data integrity | Disposable migrations and RLS, failed work rollback, restricted Nest reader and worker, concurrent payments, webhook replay, duplicate journal entries, settlement and branch attribution. | branch3, integration, staging and backend/tests/test_core_integrity_0034.py |

## Database evidence

PostgreSQL 18.4, one head 0037_clinical_acceptance. Recovery rehearsal reported backup 0.61 s and restore 2.40 s. Four ledger entries checked with zero unbalanced entries. The 30-request local staging sample had zero errors and p95 49.12 ms. The administrator browser script verified DB effects and fixture restoration. No user cluster was migrated or restored. Local results do not guarantee disaster recovery under production load.

## Residual clinical gate

No confirmed P0 bypass in the executed cases. Every role and state combination still requires review, including cancelled clinical orders versus appointment cancellation, professional expiry, suspended facilities, independent reviewers, specimen rejection and repeated retests, invalid or late device input, attestation and credential lifecycle. Missing or failed QC, active holds, unavailable authorization and revoked consent must continue to deny protected actions. Independent pathologist, quality, governance and security owners must validate actual policies, evidence and hardware before any activation.
