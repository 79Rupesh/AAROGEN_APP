# VAULT-002 production isolation evidence

The review used a fresh loopback PostgreSQL cluster, synthetic identities, synthetic documents and temporary keys. The runner applied the existing clinical migration lineage to its disposable database and created PHR tables only in `phr_sandbox`. The restore test used a separate temporary database on that cluster.

| Boundary | Evidence |
| --- | --- |
| Production routes | PHR routes are registered only by the standalone PHR application factory. The production FastAPI OpenAPI map retained 113 paths and the same hash before and after hardening. |
| Clinical writers and deployment | The 1,687-file production manifest covering the production entry point, API, core, services, Alembic, infrastructure and Nest source retained the same hash. |
| Production database and permissions | The runner generated database roles and credentials, then checked the disposable public relation, column, RLS and ACL catalog before and after the test. |
| Sandbox DDL | The initializer refuses non-testing environments and non-loopback databases. It enables and forces RLS for seven PHR tables, adds patient ownership and patient-qualified parent/child constraints, and narrows immutable-table privileges. |
| Keys and storage | KMS, scanner and storage tests use mock material, SDK stubs and synthetic HTTP responses. No real provider endpoint, public bucket or production key was used. |
| Data | All documents are generated synthetic PDFs or images. No real patient report was read. WEB-001 was not started. |

No production activation occurred. Credentialed provider acceptance and separate production approval remain required.

**Final Live Isolation Check (2026-12-08):** `PROD_PATHS: 113`, `PHR_OR_VAULT_ROUTES: []`, `PHR_TABLES_IN_PROD: []`, and `Public relation/column/ACL snapshot matched before and after VAULT-002.`
