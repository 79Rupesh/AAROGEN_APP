# AAROGEN test report

## LAB-002 · 10 December 2026

LAB-002 on disposable PostgreSQL 18.4 passed four tests including a real Chromium journey through collection and payment. The booking-origin signed release and doctor browser scenario remain open. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

## VAULT-002 medical document custody

The standalone PHR application was exercised on a disposable PostgreSQL cluster with synthetic documents, restricted RLS credentials, cryptographic mock keys and offline provider contracts. A separate database received the restored encrypted catalog. See the [VAULT-002 security test report](AAROGEN_VAULT_002_SECURITY_TEST_REPORT.md) for exact commands, counts and warnings.

## VAULT-002 independent verification

The independent audit added nine dedicated verification files and nine review documents. The last successful isolated PostgreSQL run before the final hardening edits passed 93 tests with four Windows event-loop warnings. After those edits, Ruff and Mypy passed, compileall passed, and targeted offline storage/scanner/KMS/resource tests passed. The full post-hardening PostgreSQL rerun remains pending because the temporary-cluster approval budget was exhausted. [Independent audit](AAROGEN_VAULT_002_VERIFY_SECURITY_AUDIT.md)

## AUTH-003 vault, profile and report compatibility

8 December 2026. The final `python test/run_parity.py --browser` run exited 0 and stopped the temporary PostgreSQL server. It recorded 85 FastAPI passes, 32 Node passes with zero skips and two Chromium passes. Tests used synthetic users, independent FastAPI and Nest processes, a fresh PostgreSQL 18 cluster at revision 0019 and temporary report storage. Chromium used the rebuilt Next.js production frontend. The test forwarded API requests to the real services and switched only the self-profile read from FastAPI to Nest.

| Verification | Observed result |
| --- | --- |
| FastAPI suite | 85 passed. Includes login, refresh, logout, expiry, inactive users, tenant isolation, Health ID recovery and legacy identity linkage. |
| Nest / cross-service suite | 32 passed. Compared both profiles, including an owner with both keys, a legacy unpadded patient key, missing and malformed registrations, rotated/revoked doctor keys, an unrelated non-doctor with a registry row, and the restricted reader's denied columns. |
| Chromium legacy patient vault | Opened the signed PDF before switching profile services, then adopted and unlocked the original encrypted envelope. Compared the downloaded PDF header and SHA-256 before and after adoption, backup recovery and patient rotation. Another signed-in account could neither adopt the envelope nor retrieve the report. A wrong passphrase left storage empty. |
| Report signature boundary | With the signer public metadata deliberately omitted from one otherwise authentic encrypted bundle, the browser refused to display or download it. The original signed bundle then opened successfully. |
| Chromium doctor vault | Adopted and unlocked the old doctor envelope. After the real issuer committed v2, the fixture interrupted the response. Reloading the Nest profile promoted the confirmed encrypted v2 candidate and retained the old encrypted envelope. Both browser scenarios passed. |
| Authorized doctor report after rotation | The v1 capsule was denied after rotation. Following patient-authorized re-sharing, v2 decrypted byte-identical PDF content. The ciphertext, nonce, signature and digest were unchanged. Subsequent key or consent revocation denied access. |
| Branch design rehearsal | The schema-owner catalog contained no branch relation or column. For two synthetic labs and three branches, the proposed composite foreign keys rejected both a foreign branch and a foreign staff membership. Transaction rollback removed the prototype. The running tenant guard denied attempted branch scope. |

Run `npm run build` in `frontend/`, then `python test/run_parity.py --browser` in `backend-nest/`. The Python suite reported eight framework deprecation and test-collection warnings. The frontend build generated 127 pages. Frontend lint, TypeScript checking and Prisma schema validation passed. See the [Chromium tests](../frontend/e2e/auth-vault-compatibility.spec.ts), [isolated runner](../backend-nest/test/run_parity.py) and [contract](AAROGEN_AUTH_003_IMPLEMENTATION.md).

## AUTH-002 session and tenant parity

7 December 2026. The final run used a new loopback PostgreSQL 18 cluster, a generated signing secret, synthetic accounts and laboratory records, and separate migrator, FastAPI and Nest reader roles. Alembic used the existing revisions through 0019. The database default was Asia/Kolkata and the Nest reader used UTC. The runner shut down FastAPI and PostgreSQL and removed its temporary data.

| Command from `backend-nest/` | Actual result |
| --- | --- |
| `python test/run_parity.py` with `PG_BINDIR` pointing to PostgreSQL 18 | Exit 0. Prisma generation and TypeScript compilation passed. The real HTTP issuer and verifier ran together. |
| FastAPI `python -m pytest tests -q` within that runner | 85 passed, including login/lockout, logout, refresh reuse, account sessions, Health ID issuance, legacy card linkage to the same patient UUID, and recovery. Eight existing warnings concerned event-loop deprecations, ORM class collection and a deprecated HTTP status name. |
| Node `node --test` on both Nest test files within that runner | 30 passed, zero failed or skipped. Includes live and unavailable readiness, authorized and denied profiles, tenant permissions, actual PostgreSQL RLS and concurrent connection reuse. |
| `npm run prisma:validate` | Schema valid. |
| `npm audit --omit=dev --audit-level=high` | Zero known production dependency vulnerabilities reported by npm. |

The tests used FastAPI-issued cookie and bearer credentials. Nest returned 401 for missing, malformed, expired, revoked, other-owner or incorrectly signed credentials and for unexpected issuer, audience and algorithm. A disabled account returned 403. Reusing a rotated refresh token invalidated the associated session in both services. An unavailable database or unavailable verifier configuration returned 503 for a credentialed request.

Each laboratory saw its own synthetic row. Selecting the other tenant was denied, and an explicit SQL filter for the other tenant inside an authorized read returned zero rows. The same JWT lost access after role downgrade, membership deactivation or removal, or lab deactivation. Branch scope, missing lab and a platform admin without membership were denied. Two distinct PostgreSQL connections were reused after commit and rollback with empty context and zero visible resource rows. The suite also checked column grants, CSRF, allowed audit fields, response caching, cross-origin headers and rate limiting.

The first comparison against the live issuer found a 5½-hour shift in `created_at`. Requiring UTC on Nest connections fixed the returned instant. The final run also verified session validity 60 seconds before expiry and rejection one second after expiry using the PostgreSQL clock. See the [integration runner](../backend-nest/test/run_parity.py) and [profile contract](AAROGEN_AUTH_002_IMPLEMENTATION.md).

## [✓] Passed

- `npx tsc --noEmit` in `frontend`: completed successfully.
- `python -m compileall app` in `backend`: completed successfully.
- FastAPI CORS configuration import/assertion: passed; allowed headers include `X-CSRF-Token` and wildcard origins are rejected for string configuration.
- FastAPI `OPTIONS /api/v1/auth/me` preflight from `http://localhost:3000`: passed with the expected credentialed origin response.
- Source search: no browser-side `127.0.0.1:8000` or `NEXT_PUBLIC_API_URL` fallback remains under `frontend/src`.

## [~] Environment-blocked

- `npm run build`: started but failed while Next attempted to fetch the Google-hosted Inter font, ending with `EACCES`; this is an environment/network permission failure rather than a TypeScript error.
- `pytest tests/test_auth.py -q`: did not return within the available test window. It requires the configured database/test service; no test data or database was reset.

## Commands

Backend:

```powershell
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```powershell
cd frontend
npm run dev -- -H 0.0.0.0
```

Required development variables are documented in `backend/.env.example` and `frontend/.env.example`. Production still requires strong `SECRET_KEY`, `OTP_PEPPER`, a real SMS provider, and its provider credentials.

## 7 December 2026 — Numeric cards and NestJS readiness

All healthcare records used in this run were synthetic. The PostgreSQL 18 test cluster used a new data directory, random credentials, a dedicated database and loopback networking. Migrations ran as the migration role. API and RLS tests used the restricted application role. The existing installation received no migration or clinical writes.

| Command / directory | Actual result |
| --- | --- |
| `python -m alembic upgrade 0018_audit_inbox_indexes`, then `python -m alembic upgrade head` / backend | Applied the existing migration chain and revision 0019. |
| `python -m alembic downgrade 0018_audit_inbox_indexes` on the empty test DB / backend | Passed. A subsequent upgrade returned to 0019. |
| `python tools/verify_health_id_migration.py` with the dedicated 0018 test URL / backend | Passed. Historical card alias, patient UUID, MRN and order linkage survived. Unissued identity remained unissued. Per-person migration audit persisted. Populated downgrade refused and retained the mapping. |
| `python -m pytest tests -q -p no:cacheprovider --tb=short` / backend | **85 passed, 8 warnings**. Includes issuance/checksum, forced collision retry, concurrent requests for one doctor account, legacy-card lookup/intake/consent, recovery, RLS, authentication, billing, clinical workflow and report access. Warnings cover Windows asyncio policy deprecations, pytest class collection and a deprecated HTTP status alias. |
| Live `app.openapi()` compared with `backend/aarogen_openapi.json` | Exact JSON equality. 127 HTTP operations on 113 paths. |
| `npm run lint` and `node_modules/.bin/tsc --noEmit` / frontend | Both passed. No lint warnings or errors. Next reports the lint command itself as deprecated. |
| `npm run build` / frontend | Passed; 127 pages generated. Lint also ran separately because this build skips it. |
| `node node_modules/@playwright/test/cli.js test --workers=1 --reporter=line` / frontend | **8 passed**, including a live shared-phone recovery on a mobile viewport with two consumed OTPs. Desktop/reload card ID and QR payload matched the server. |
| `prisma db pull` against 0019 / backend-nest | Introspected 34 models. The tool reported RLS on 16 tables, check constraints, expression indexes and column comments requiring separate DDL ownership. |
| `npm run prisma:validate`, `npm test` with `NEST_TEST_DATABASE_URL` / backend-nest | Schema valid. Prisma generation and TypeScript compilation passed. **2 HTTP tests passed, 0 skipped**. The reachable restricted database returned 200, an unreachable database returned 503, Swagger declared both, and the clinical card path was absent on the shadow service. |

### Reproducing the browser recovery test

Production dependency checks used `npm audit --omit=dev --audit-level=high` in both Node applications. The existing frontend returned zero known vulnerabilities. The first NestJS audit reported three high findings along the Prisma configuration dependency chain. A scoped override pins Effect 3.22.6. The final NestJS audit returned zero known vulnerabilities; PostgreSQL introspection was repeated against the updated lockfile.

Start the backend from `backend/` with `python tests/serve_browser_fixture.py` using an explicit local `DATABASE_URL` ending in `_test`, `ENVIRONMENT=testing` and `SMS_PROVIDER=mock`. Set `E2E_SMS_OUTBOX` to a fresh directory path under a private temp directory. The fixture creates that mailbox. The optional `E2E_API_PORT` defaults to 8000. Build the frontend with `API_INTERNAL_URL` pointing at this service and serve the build with its matching public and static files. Set the same `E2E_SMS_OUTBOX` for Playwright and `E2E_BASE_URL` to that frontend origin. The test reads only its synthetic SMS deliveries, posts normal API requests and verifies the number displayed in the browser. The fixture is excluded from the deployment image.

### Failures encountered and limits

- PostgreSQL initdb could not create its restricted Windows process token inside the sandbox. The approved retry created an isolated loopback cluster.
- The first frontend lint run found four unused declarations. They were removed and the final run passed.
- The initial eight-test browser run used a reused standalone staging directory and served the prior recovery form. Seven passed and the recovery field lookup timed out. A fresh staging directory served the current built page and all eight passed.
- The sandbox blocked npm registry access. Dependency resolution and installation completed with approved network access. npm reported lifecycle-script approval notices; Prisma generation, introspection and compilation all subsequently ran successfully.
- Flutter and Tauri have no application sources in this checkout; native builds and device tests remain pending. No production provider SMS, object-storage/KMS, physical analyzer/printer, full restore rehearsal or production-volume migration was tested in this session.
