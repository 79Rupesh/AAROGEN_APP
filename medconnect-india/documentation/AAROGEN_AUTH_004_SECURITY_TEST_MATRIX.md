# AUTH-004 security test matrix

All nine AUTH-004 checks passed under the disposable runner. Actual run totals and migration evidence are in the [regression report](AAROGEN_AUTH_004_REGRESSION_REPORT.md).

| Independent test in the AUTH-004 module | Evidence checked |
| --- | --- |
| `test_authentication_csrf_and_resolution` | Actual application login issues the credentials. Missing authentication and a header-only actor return 401. A reviewer header added to a valid token returns 403. The allowed response identifies the authenticated account. An unrelated lab rejects a step-up request. A cookie read succeeds. Missing/wrong CSRF fails, matching CSRF succeeds. Expired and explicitly revoked sessions return 401. |
| `test_scope_stepup_and_replay` | A foreign lab, unassigned site and nonexistent site are denied. Stale confirmation and a client timestamp are denied. Fresh password confirmation permits the void. Concurrent identical requests return the same response and produce one permanent void audit. The same replay after revocation is denied. |
| `test_concurrent_revocation_and_audit_rollback` | Revoking journal INSERT forces 503 and preserves the old active assignment. A concurrent void either precedes a committed revocation or is denied. A subsequent request using the old token is denied. The denial persists in an independent transaction. A failed denial insert returns 503. |
| `test_small_cells_repeated_queries_and_filters` | Seven invoices for one patient do not satisfy the privacy threshold. A five-distinct-patient cell can be published. Alternate date, branch and total filters return 422. Changes to source data do not change a published response. A second publication for the same lab is rejected. |
| `test_fastapi_nest_live_decisions` | Compares 13 real decisions, including valid named work, wrong case, withdrawn mandate, expired pathologist assignment, branch revocation and disabled lab membership on existing sessions. |
| `test_catalog_and_direct_role_boundaries_for_every_table` | Enumerates every table from PostgreSQL, verifies FORCE and ENABLE, checks owner/role privileges, attempts cross-scope inserts and reads seeded rows using the actual application role. Context disappears on the same physical connection. |
| `test_case_bound_signing_and_workstation` | The sandbox rejects a changed case or digest, verifies the professional's personal Ed25519 signature, and rejects the same signer after expiry of server-side workstation evidence. Reappointing the professional requires a new accepted case handoff. |
| `test_local_unpaid_invoice_only_with_authenticated_admin` | Rejects a blank reason, a governance-only owner, paid and partially paid invoices, and a refund request. No successful void audit is produced by these denials. |
| `test_production_router_and_metadata_exclude_sandbox` | Checks production OpenAPI paths and both ORM metadata registries. |

The five BRANCH-002 policy regression tests use synthetic actor values through a test-only dependency override. The transport removes the historical fixture headers before sending the request to ASGI. The AUTH-004 integration tests use the default authentication dependency and real persisted login sessions. [Integration assertions](../backend/tests/test_auth004.py) · [historical fixture boundary](../backend/tests/branch_test_support.py).

The separate [clinical acknowledgement diagnostic](../backend/tests/auth004_clinical_diagnostic.py) checks an existing clinical workflow outside the branch adapter. Its result is counted separately in the regression report.
