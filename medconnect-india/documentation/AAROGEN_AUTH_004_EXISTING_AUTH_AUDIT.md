# AUTH-004 existing authentication audit

The integration uses the existing FastAPI issuer and session records. The BRANCH-002 factory previously constructed its actor from three request headers. Those headers supplied a user UUID, a reviewer flag and a timestamp. They could not establish identity, professional eligibility or recent reauthentication. The standalone app now resolves the actor through the application's existing dependency. [FastAPI authentication](../backend/app/api/deps.py) · [sandbox adapter](../backend/app/branch_sandbox/integration.py).

| Boundary inspected | Existing behavior and integration decision |
| --- | --- |
| Login and JWT | FastAPI signs an access token with subject, issue time, expiry and session ID. The existing JWT decoder checks the configured key, algorithm and access type. AUTH-004 tests obtain the actual token from the login handler. |
| Cookie and CSRF | Login issues an HttpOnly access cookie. Unsafe requests authenticated by cookie require the matching nonempty CSRF header and cookie. Bearer credentials follow the native-client path. |
| Session and membership | FastAPI loads the active user, session and lab memberships. Its clinical tenant dependency maps five lab roles to named permissions. An owner tenure is a distinct governance capacity. A current lab membership and matching current site appointment are required for ordinary staff. |
| Step-up | BRANCH-002 checked the age of a timestamp supplied by the caller. The inspected production authentication code exposes no equivalent branch step-up attestation. The isolated app verifies the user's password with the existing Argon2 verifier and records confirmation for that session and lab. |
| Nest | The credential verifier uses JOSE, validates the claim shape and checks CSRF for unsafe cookie requests. SessionAccess resolves live users, sessions and memberships inside a read-only transaction. TenantReader continues to reject explicit branch scope on the existing service. |
| Database context | Existing tenant code uses transaction-local PostgreSQL settings. AUTH-004 also scopes actor and session to the same transaction. The dedicated Nest reader checks the database role, row security, read-only mode and residual tenant context at checkout. |
| Audit and denial | BRANCH-002 keeps a successful mutation and its audit in one transaction, and has a separate session factory for denial records. AUTH-004 sets the denial transaction's tenant context, restricts journal privileges and reports an unavailable sink. |

Consult the [FastAPI login](../backend/app/api/v1/auth.py), [role map and session validation](../backend/app/api/deps.py), [Nest credentials](../backend-nest/src/auth/credentials.ts), [Nest session reader](../backend-nest/src/auth/session.ts), [database wrapper](../backend-nest/src/database.ts) and [original verification report](AAROGEN_BRANCH_002_VERIFY_SECURITY_REPORT.md).
