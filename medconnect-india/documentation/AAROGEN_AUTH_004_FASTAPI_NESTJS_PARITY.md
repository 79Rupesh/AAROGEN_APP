# AUTH-004 FastAPI and NestJS parity

Both adapters use the same PostgreSQL operation predicate and the same FastAPI-issued token against the same disposable database. The FastAPI sandbox uses the existing user dependency. The Node test adapter invokes the real Nest SessionAccess and Database reader, sets transaction-local scope and asks for an authorization decision. It returns the resolved actor only on success. [FastAPI adapter](../backend/app/branch_sandbox/integration.py) · [Nest test adapter](../backend-nest/test/branch_auth004.mjs).

| Case | Expected decision |
| --- | --- |
| Admin at assigned A, technician at A, admin at B | Admin may void at A. Technician and unassigned admin are denied. |
| Same token under another laboratory | Denied, including when the supplied branch UUID exists. |
| Owner and delegated admin before change | Verified owner may govern. The mandated branch admin may manage the routine roster. |
| Pathologist and named case | Assigned verification case is allowed. Another order is denied. |
| Same tokens after changes | Revoked branch assignment, disabled lab membership, withdrawn roster mandate and expired pathologist appointment deny immediately on the next request. The admin retains their independently authorized local billing operation. |

The paired test asserts both HTTP-equivalent status and actor UUID for 13 decisions. Nest only evaluates read decisions in this integration. FastAPI performs the tested sandbox writes, including step-up and the actual void. The existing Nest service keeps its production route surface and its stricter JWT shape requirements. A repeatable-read decision has transaction-snapshot semantics. No Nest output is accepted as a reusable write grant. [Paired assertions](../backend/tests/test_auth004.py) · [existing Nest tenant guard](../backend-nest/src/auth/tenant.ts).
