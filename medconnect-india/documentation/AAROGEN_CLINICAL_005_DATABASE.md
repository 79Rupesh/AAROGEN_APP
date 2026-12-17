# CLINICAL-005 database | TEST ONLY

Migration `backend/alembic/versions/0027_clinical_005.py` follows `0026_clinical_004`. Apply only in the disposable runner. It adds unique tenant/order/version and composite reference indexes on diagnostic_reports. Existing signed bytes stay in place. Migration stops on duplicate source versions. Never resolve a duplicate by silently deleting an issued report.

| Object | Integrity and access |
|---|---|
| diagnostic_reports | UUID per publication, family by tenant and order. A trigger rejects updates and deletes on signed FINAL or AMENDED rows. |
| report_key_capsules | Patient capsule updates and deletes are rejected. Consent-specific Doctor capsules retain their existing revocation lifecycle. |
| booking_sandbox.correction_log | Append only. Primary key request and revision. Unique draft at request creation. Composite FK to issued version. Member, session and assignment predicates restrict read and append. |
| booking_sandbox.correction_inbox | Minimal per-revision assignment/operational event. Source event and actor must agree. Current authorized site managers get aggregate API counts. Named pathologist gets the stage on an active review task. |
| booking_sandbox.version_notice | One successor at the next integer version within the same tenant and order. One terminal transition per source. Hold is distinct. Reads require the same tenant and source. Recipient and grant matching are enforced by protected API handlers. |

All three new tables enable and force RLS, revoke public access, limit the runtime role to policy-filtered SELECT and INSERT, and reject changes to history. Restricted tests use medconnect_app_user. Setup, corruption/failure simulation and persisted evidence checks use the disposable fixture role.

The supported empty rehearsal runs head, downgrade to 0020, upgrade to 0023, insert an archived publication and analyzer binding, then upgrade to head and compare. The migration refuses destructive rollback after correction evidence exists. Use a reviewed forward migration for a populated environment. No production migration or restore rehearsal took place.
