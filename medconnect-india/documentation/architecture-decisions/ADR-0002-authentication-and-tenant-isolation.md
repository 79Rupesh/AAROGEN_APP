# ADR-0002: Authentication & PostgreSQL Row-Level Security (RLS) Tenant Isolation

## Status
Accepted

## Context
MedConnect India is designed to serve as a national pathology laboratory management and healthcare data platform connecting thousands of independent diagnostic laboratories across India. In a multi-tenant healthcare environment:
1. Laboratories compete with one another and must have 100% mathematical guarantees that cross-laboratory data leaks are prevented.
2. Relying on application developers to remember `WHERE laboratory_id = :id` on every SQL query is inherently brittle and vulnerable to accidental data leakage.
3. Simply placing a `laboratory_id` in a JWT and trusting it creates a spoofing vulnerability where compromised tokens or front-end manipulations could query unauthorized tenant data.
4. Passwords must be protected using modern memory-hard cryptographic algorithms resistant to GPU cracking clusters.

## Decision
1. **Password Hashing:** Adopted **Argon2id** (`time_cost=2, memory_cost=65536, parallelism=4`) as the default hashing algorithm.
2. **Session & Token Architecture:**
   - Short-lived signed JWT access tokens (15-minute lifespan).
   - Opaque rotating refresh tokens (7-day lifespan) with SHA-256 database hashing and **token family tracking** for automatic reuse/replay detection.
   - HttpOnly, SameSite=Lax cookies for web clients with Bearer token header support.
3. **Database Tenant Isolation:**
   - Implemented **PostgreSQL Row-Level Security (RLS)** forced on all tenant-owned tables (`ALTER TABLE ... FORCE ROW LEVEL SECURITY`).
   - Use transaction-scoped tenant context via `SELECT set_config('app.current_tenant_id', :tenant_id, true)`. The `true` parameter binds the setting strictly to the active transaction (`is_local=true`), purging the context upon transaction commit or rollback.
   - Fail-closed policy: If `app.current_tenant_id` is empty or missing, `current_setting('app.current_tenant_id', true)` evaluates to null, returning exactly 0 rows.
   - Database Role Separation: The application connects using `medconnect_app_user`, a restricted role with `NOSUPERUSER` and `NOBYPASSRLS`. Table creation and DDL migrations are executed separately by `medconnect_admin`.
4. **Backend Authorization Enforcement:**
   - Incoming requests with a `laboratory_id` are checked on the server against the active database records of `laboratory_memberships` for that user.
   - Role-Based Access Control (RBAC) verifies permissions (`LAB_ADMIN`, `PATHOLOGIST`, `TECHNICIAN`, `RECEPTIONIST`) prior to setting tenant context.

## Consequences
- **Positive:** Even if application logic contains an unconstrained query, PostgreSQL's kernel enforces tenant boundaries. Connection pooling cannot leak tenant state due to transaction-local `set_config` scoping.
- **Trade-off:** Migrations must explicitly grant DML permissions to the restricted application role and enable RLS on every newly introduced tenant table.
