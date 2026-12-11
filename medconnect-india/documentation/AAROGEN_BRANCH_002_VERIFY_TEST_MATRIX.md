# AAROGEN BRANCH-002-VERIFY — Test Matrix

| Test ID | Scenario | Expected Result | Actual Result | Status | Evidence | Unresolved Risk |
|---|---|---|---|---|---|---|
| `B2-D1-01` | First-owner claim by self vs independent reviewer | Self `403`, reviewer `201`, duplicate `409` | Self `403`, reviewer `201`, duplicate `409` | **PASS** | `test_branch_002_sandbox.py`, `test_branch_002_verify_workflows.py` | Header-based actor in sandbox |
| `B2-D1-02` | Ownership transfer & unavailable-owner 2-reviewer recovery | Standard transfer needs accept+approve; recovery needs 2 distinct reviewers | Matched expected (`202` -> `200`, same reviewer `403`) | **PASS** | `test_d1_ownership_transfers_recovery_and_duplicate_prevention` | None in sandbox |
| `B2-D2-01` | Unverified site activation & unauthorized activation | Unverified `409`, outsider `403`, verified+admin `200` | Matched expected | **PASS** | `test_d2_d3_d4_d5_d6_d7_complete_workflows` | None |
| `B2-D2-02` | Owner summary small-cell suppression (`< 5`) | Counts `< 5` suppressed | `"<5 (suppressed)"` returned | **PASS** | `test_branch_002_sandbox.py` | Differencing filters not tested |
| `B2-D3-01` | Branch worklist access, cross-branch, cross-lab, revocation | Assigned `200`, unassigned/cross-lab/revoked `403` | Matched expected | **PASS** | `test_d2_d3_d4_d5_d6_d7_complete_workflows` | None |
| `B2-D4-01` | Pathologist key, >7d term, remote disabled, expiry, rotation | >7d `422`, remote/expired/revoked/wrong-branch `403`, valid `201` | Matched expected | **PASS** | `test_d2_d3_d4_d5_d6_d7_complete_workflows` | None |
| `B2-D5-01` | Same-lab handoff & ack vs cross-lab handoff | Same-lab `201`/`200`, cross-lab `403` | Matched expected | **PASS** | `test_d2_d3_d4_d5_d6_d7_complete_workflows` | None |
| `B2-D5-02` | D5 unpaid-only voiding, paid/partial/cross-branch/refund rejection, idempotency | Unpaid+reason `200` + 1 audit; paid/partial `409`; cross-branch/refund `403`; no-reason `422` | Matched expected | **PASS** | `test_branch_002_sandbox.py`, `test_d2_d3_d4_d5_d6_d7_complete_workflows` | None |
| `B2-D6-01` | Legacy ownership `LEGACY_UNASSIGNED` two-reviewer release | Same reviewer `403`, 2nd distinct reviewer `200` | Matched expected | **PASS** | `test_branch_002_sandbox.py` | Conflicting evidence branch not automated |
| `B2-D7-01` | 5-min step-up freshness & durable denial sink | Stale (>5m) `403`; denials persisted | Matched expected | **PASS** | `test_d2_d3_d4_d5_d6_d7_complete_workflows` | Audit-insert failure injection not forced |
| `B2-RLS-01` | PostgreSQL `ENABLE`+`FORCE RLS`, `NOSUPERUSER`/`NOBYPASSRLS`, pool cleanup, composite FK | `(True, True)`, `(False, False)`, 0 rows on reused pool, `IntegrityError` on forged `branch_id` | Matched expected | **PASS** | `test_postgresql_rls_flags_role_isolation_and_pool_cleanup` | 5 governance/audit tables lack RLS in sandbox |
| `B2-CONC-01` | Concurrent `asyncio.gather` invoice void race | One `200`, one `409`, exactly `1` audit row | `[200, 409]`, `len(audits) == 1` | **PASS** | `test_concurrency_races_and_atomic_rollback` | None |
