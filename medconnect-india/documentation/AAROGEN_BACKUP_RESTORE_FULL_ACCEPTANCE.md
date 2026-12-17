# AAROGEN BACKUP RESTORE FULL ACCEPTANCE

15 December 2026 · TEST ONLY · Production BLOCKED

## What was restored

`backend/tests/integration_restore.py` permits only the loopback fixture_admin connection to aarogen_auth004_test under testing. It exports a PostgreSQL repeatable-read snapshot and passes its ID to pg_dump -Fc. pg_restore --exit-on-error --single-transaction replays the custom archive into a new restore_<random> database from template0 on the same temporary cluster. Passwords stay out of tool arguments. The runner discards the temporary dump and destination database. Cluster roles are pre-provisioned. Neither the user database nor an external backup is a restore target.

| Evidence class | Source and check |
| --- | --- |
| Patient and consent | global_patients and consent_grants. Sorted row hashes include permanent IDs and grant state |
| Clinical | clinical_consultations and clinical_prescriptions. Only the coordinated mobile scenario requires actual rows. An empty table must not count as evidence of a clinical record |
| Intake | booking_sandbox.bookings and test_orders, with count and full row digest |
| Signatures and objects | diagnostic_reports, pathologist_signing_keys and report_key_capsules. Synthetic report storage is DB ciphertext. Retrieval uses the db: reference, nonce, payload and signer metadata |
| Gateway | gateway_test.frame and gateway_test.slot with synthetic scoped ingestion |
| History | mobile_notice.inbox, audit_events and alembic_version |
| Access | Column grants for app, reader and notification worker. Every RLS and FORCE flag, policy name, command, role set, mode, USING and WITH CHECK is compared |
| Recipient isolation | The restricted application login must see zero reports with missing scope, retrieve V1 and V2 only with the correct tenant and see zero again after changing tenants. Ed25519 verification uses the associated key and canonical signed payload |

## Failure and correction

The baseline backend-integration backup test passed for patient count and migration revision. In the first populated replay, HTTPS4 failed a combined equality assertion. HTTPS6 used a synchronized snapshot and found three policy text differences. No mismatch was reported for row hashes, grants or enforcement flags. A separate isolated test reproduced the same differences without a browser.

PostgreSQL distributed a varchar-array cast across the elements for the consultation and prescription select policies. It also flattened nested AND terms on booking_sandbox.version_notice. The comparison now uses the destination PostgreSQL parser on both differing catalog predicates via temporary views. It does not run the predicates against patient data or rewrite existing policies. It still requires matching role sets, commands, policy modes and expression definitions. A negative control replaces the consultation guard with true and requires rejection.

```powershell
$env:PYTEST_ADDOPTS='-k test_policy_roundtrip'
python -u backend-nest/test/run_parity.py --backend-integration
```

First comparison failed. After correction, 1 passed, 24 deselected, 4 warnings in 28.26 s, exit 0. The [test report](AAROGEN_BACKEND_INTEGRATION_001_FIX_TEST_REPORT.md) records the populated results separately.

## Recovery limits

The isolated VAULT-002 suite returned 98 passes on its own PHR schema. It does not establish recovery of an external production object store, KMS, provider credentials, global roles, mobile keychains or a lost patient-held key. No universal decryption key was introduced. Independent-host disaster recovery, retention, recovery times and approved storage verification remain open.

## Populated replay result

**VERIFIED WITH LIMITATIONS** on 15 December. The coordinated HTTPS selection finished with 1 pass, 9 other cases deselected and 4 warnings in 345.12 seconds, exit 0. This time the dump contained consultations and prescriptions. All 14 required tables were populated. Counts and row digests, RLS and FORCE flags, policy definitions and column privileges matched. The restricted application role saw no report without a tenant, read both versions for the correct lab, validated each DB locator, nonce, ciphertext and Ed25519 signature and then saw no reports with a different tenant. The temporary destination and dump were discarded. Android separately exercised recipient decryption on the live synthetic records. The restore verifies ciphertext and signatures under a scoped SQL role, not a post-restore device login.

For the exact Python and PowerShell settings, see the coordinated section of the [regression log](AAROGEN_BACKEND_INTEGRATION_001_FIX_TEST_REPORT.md). The separate negative control still rejects a changed predicate. No external storage recovery or fresh-machine deployment is implied.

The independent unfiltered HTTPS run also returned 10 passes and 4 warnings in 200.37 seconds, exit 0. Its non-mobile restore allowed empty consultation and prescription tables. The earlier coordinated run above required both to be populated.
