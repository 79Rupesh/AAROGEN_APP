# AAROGEN BRANCH-002-VERIFY — Concurrency & Failure Scenarios

## Verified Failure & Concurrency Scenarios
1. **Concurrent Invoice Void Race (`test_concurrency_races_and_atomic_rollback`):**
   - Two simultaneous `POST .../invoices/{id}/void` requests with distinct `request_uuid`s executed via `asyncio.gather`.
   - Row-level `SELECT ... FOR UPDATE` + `expected_revision` check serialized the writes: exactly one returned `200 OK` and the second returned `409 Conflict` (`Stale invoice revision`), producing exactly `1` `INVOICE_VOIDED` audit event.
2. **Duplicate Idempotency Replay (`test_branch_002_sandbox.py`):**
   - Replaying the exact `request_uuid` + body returned `200 OK` with identical payload and `1` audit row.
3. **Composite FK Rollback (`test_postgresql_rls_flags_role_isolation_and_pool_cleanup`):**
   - Cross-lab `(laboratory_id, branch_id)` insert raised `IntegrityError` and rolled back cleanly.
4. **Durable Denial Sink (`_record_denial`):**
   - Rejected void attempts and unassigned branch worklist reads persisted `SandboxDenialLog` rows via a separate session even when the main request raised `403`/`409`/`422`.
5. **Active Session Revocation (`test_d2_d3_d4_d5_d6_d7_complete_workflows`):**
   - Revoking a technician's branch membership immediately caused subsequent worklist requests with the same `x-sandbox-user-id` to return `403`.
6. **Non-BRANCH-002 Suite Failure Observed:**
   - Full `pytest tests` run (`91` total): **`87 passed, 4 failed`** (`test_clinical_core.py`, `test_lab_billing.py`, `test_numeric_health_id.py`, `test_portal_handoff.py` failed with `UndefinedTable: relation "clinical_entries" does not exist` on `test_pgdata`, because `0011..0019` production migrations were intentionally not modified).
