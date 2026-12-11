# AUTH-004 PostgreSQL row-security review

The installer enumerates the standalone SQLAlchemy metadata, enables and forces RLS on every sandbox table, removes public schema/table access and grants the runtime role only the operations required by that table. All policies have both a read predicate and a write check against the transaction's laboratory. A missing tenant produces no matching rows. The runtime login is neither a superuser, a BYPASSRLS role nor the owner of these tables. [Schema and grants](../backend/app/branch_sandbox/models.py).

| Tables inspected | Additional protection or role |
| --- | --- |
| `owner_tenures`, `ownership_transfers` | Forced laboratory policies now cover both governance tables. Requests check the actor's capacity. |
| `idempotency_records` | Lab plus authenticated actor. The writer can insert and read. |
| `branch_audit_events`, `branch_denial_logs` | Lab-qualified append-only journals. The writer cannot update, delete or truncate their rows. |
| `laboratory_branches`, `branch_memberships`, `branch_admin_mandates` | Forced tenant predicates on the underlying tables. Authoritative branch decisions additionally check role, assignment interval, site and owner-issued mandate. |
| `pathologist_assignments`, `pathologist_signing_keys`, `signed_reports` | Tenant confinement for each. Signed versions are append-only for the runtime role. |
| `branch_record_origins`, `branch_work_handoffs`, `branch_invoices`, `record_ownership_reviews` | Forced tenant predicates, with branch, record and task checks at the operation boundary. |
| `authorization_evidence`, `published_summaries` | Trusted inputs and fixed outputs are read-only to the application. |
| `session_confirmations` | Tenant and session must match for reading or writing a confirmation. |

The direct SQL test compares the complete live PostgreSQL catalog to the metadata, seeds a real row for every table, reads as the restricted runtime role, then attempts cross-lab and missing-context inserts for every table. It verifies authorized visibility, denied writes and zero foreign rows. The same physical connection is reused after transaction completion. Across 18 tables this exercises 36 off-scope reads and 36 rejected insert attempts. A separate existing test also checks an actual one-connection pool. [AUTH-004 tests](../backend/tests/test_auth004.py) · [pool and composite FK tests](../backend/tests/test_branch_002_verify_rls_concurrency.py).

The database trusts transaction context supplied by the service. The test models an application client and a restricted SQL connection with selected context. A compromised database credential that can choose its own trusted settings is a different boundary. Branch permissions inside a laboratory are operation-level controls. Tenant RLS alone does not provide branch isolation to unrestricted same-tenant SQL.
