# AUTH-002 implementation

NestJS serves the signed-in user's profile at `GET /api/v1/auth/me` on the separate loopback service. FastAPI owns login, password verification, refresh, logout, session termination and production traffic. Both services read the same account and session records.

## Profile contract

| Field | Meaning |
| --- | --- |
| `id`, `full_name`, `email`, `phone_number` | Account UUID and contact data belonging to the authenticated user. Phone can be null. The account schema provides no verified-mobile flag for this response. |
| `is_active`, `account_type`, `is_platform_admin`, `is_doctor`, `is_doctor_verified` | Current account flags from PostgreSQL. Clinical access requires a separate authorization decision. |
| `global_patient_id` | Nullable linked patient UUID. The permanent card number and clinical records are outside this response. |
| `created_at`, `demo_reports_enabled` | UTC ISO timestamp at JavaScript millisecond precision, and the same environment-based demo flag as FastAPI. |
| `memberships` | Active memberships at active laboratories, ordered by lab UUID. Entries contain `laboratory_id`, `laboratory_name`, `laboratory_code`, `role` and `is_active`. An empty list is valid. |

AUTH-002 initially omitted `patient_public_key` and `doctor_public_key`. [AUTH-003](AAROGEN_AUTH_003_IMPLEMENTATION.md) restores these two validated public fields for legacy browser vault adoption. The current integration test compares the complete profile against FastAPI after normalizing timestamp precision. The profile selects no default laboratory. The Nest OpenAPI document is available at `/openapi.json`.

| Result | HTTP status |
| --- | --- |
| Valid live session and active account | 200 |
| Missing or invalid credential, expired token, missing, expired, mismatched or revoked session | 401 with a Bearer challenge |
| Deactivated account or denied tenant operation | 403 |
| Direct-peer rate limit exceeded | 429 |
| Unavailable database, unsafe database context or unsupported signing configuration | 503 for a credentialed request |

## Code and verification

The guard and session query live in `backend-nest/src/auth/session.ts`. Credential validation is in `credentials.ts`, the allowlisted response in `profile.ts`, and the route in `controller.ts`. The internal tenant reader uses `tenant.ts`, `permissions.ts` and the transaction wrapper in `src/database.ts`.

From `backend-nest/`, install the locked Node dependencies with `npm ci`. With the existing Python backend dependencies and PostgreSQL server utilities installed, run `python test/run_parity.py`. If the utilities are outside PATH, set `PG_BINDIR` to their directory. The runner creates a temporary cluster and generated test credentials, migrates it with Alembic, runs the FastAPI suite, starts the real issuer and exercises Nest over HTTP. The runner stops both services on exit. See the [test results](AAROGEN_TEST_REPORT.md), [source audit](AAROGEN_AUTH_PARITY_AUDIT.md) and [deployment configuration](AAROGEN_DEPLOYMENT_GUIDE.md).
