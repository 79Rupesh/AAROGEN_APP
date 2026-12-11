# AUTH-002 tenant authorization

Use `TenantReader.read(request, scope, query)` for a laboratory-scoped read. The server selects the required permission. A caller may identify a lab, but only the authenticated user's active database membership can authorize it.

1. Validate the signed credential and same-owner session in a read-only repeatable-read transaction.
2. Resolve the lab UUID against active memberships at active laboratories. A missing or malformed lab, an explicit branch scope, an inactive lab, or an absent, inactive or removed membership yields 403. Platform administrators require the same membership for laboratory data.
3. Check the role against the required FastAPI permission. The parity test imports the authoritative five-role matrix from Python and checks grants and denials across all 17 permissions. Permission names also used by mutating FastAPI workflows confer no write capability on this reader.
4. On the same transaction, call parameterized `set_config('app.current_tenant_id', lab, true)` and pass its Prisma transaction client to the query. PostgreSQL applies the existing policies and discards the setting on commit or rollback. Run the protected read inside the callback.

The connection wrapper checks transaction read-only mode, row security, superuser and bypass-RLS flags, and the absence of a pre-existing tenant context. A failed check aborts the read. The service ignores client-supplied user/role headers and signed tenant or platform hints when determining membership.

Revision 0019 models lab membership only. A branch-scoped request always fails closed. Patient consent, ownership, signing rights and other clinical controls require their own operation-specific checks before exposing clinical routes.

The test cluster grants the auth reader two columns on a synthetic laboratory-resource table to exercise actual row-level security. The deployment grants cover identity, membership and the two public vault-key lookups. Integration coverage includes A and B reading their own rows, an explicit attempt to read the opposite lab's row, role and membership changes on an existing token, and concurrent reads on two PostgreSQL backend PIDs. Both connections are reused without a tenant after commit and rollback. See the [test report](AAROGEN_TEST_REPORT.md) and [grant script](../backend-nest/prisma/auth-reader-grants.sql).

## AUTH-003 branch assessment

Revision 0019 has laboratories and laboratory memberships. The isolated migrated PostgreSQL catalog has no branch table or branch column. The role enum has no Lab Owner. The schema cannot establish which branch owns an existing order, report or staff assignment. A client-supplied branch UUID, lab membership or platform role cannot supply that missing evidence. The running authorization service denies every explicit branch scope.

### Proposed model for review

Introduce `laboratory_branches(id, laboratory_id, code, is_active)` with unique lab/code and lab/id pairs. Introduce `laboratory_branch_memberships(laboratory_id, branch_id, laboratory_membership_id, is_active)`. Use a unique assignment triple and composite foreign keys to the same lab's branch and existing lab membership. A staff member can be assigned to several branches. The existing lab membership supplies the role. Effective permission requires active lab, branch, membership and assignment. For branch-owned records, bind a verified branch and lab in the same read-only transaction and enforce both in RLS.

| Role | Proposed permission boundary, subject to approval |
| --- | --- |
| Lab Owner | Organization administration and delegation after an auditable ownership assignment. Clinical access requires a distinct clinical membership and branch assignment. Owner authority and transfer rules need product approval. |
| Lab Admin | Preserve existing lab administration and operational permissions within authorized branches. Assignment changes must stay within delegated scope. |
| Receptionist | Patient intake, orders and permitted collection at assigned branches. |
| Technician | Assigned-branch sample receipt/rejection, result entry and review. |
| Pathologist | Assigned-branch review, verification, signing and QC subject to existing credential and signing-key checks. |
| Phlebotomist | Preserve existing order visibility and collection within assigned branches. |

Roll out additive tables, uniqueness constraints and indexes first. Leave current lab workflows in place and require explicit verified assignments. Introduce nullable branch ownership for each approved resource type only after its attribution rule is established. Backfill from reviewed evidence and test cross-lab and cross-branch denials before enabling branch-scoped reads. To roll back an enabled deployment, disable the new reads and retain populated assignments for audit. A DDL downgrade can remove empty new tables after dependency checks. Require a verified export and an explicit data decision for populated tables.

The fixture rehearses the composite keys on transaction-local tables for two labs and three branches. It checks valid assignments, rejects both forms of cross-lab link, then rolls back. These checks cover the proposed constraints. A production schema migration awaits approval of ownership, branch delegation, legacy data attribution and cross-branch staff workflows.
