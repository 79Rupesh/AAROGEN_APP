# Tenant isolation

FastAPI resolves the active lab membership on the authenticated user, checks the role permission, and calls `set_config('app.current_tenant_id', ..., true)` within the transaction. PostgreSQL uses the runtime role and forced row-level policies on tenant-owned clinical tables. A platform administrator's organization-management capability does not grant lab-clinical access.

Patient-owned reads and doctor-consent reads have distinct authorization paths. Keep central identity lookup separate from a global directory of patient records. Lab MRN uniqueness is tenant-local. A matching public card proves neither membership nor consent.

The Nest reader sets tenant context and runs the protected query on one read-only Prisma transaction. Tests exercise two labs, missing scope, inactive staff, role changes and pool reuse under the restricted reader. Background jobs and exports require separate verification. See [Nest tenant authorization](AAROGEN_TENANT_AUTHORIZATION.md) and [FastAPI RLS integration tests](../backend/tests/test_multitenant_rls.py).
