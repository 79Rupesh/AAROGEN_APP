# AAROGEN changelog

## LAB-002 · 10 December 2026

Added revision 0021, a standalone appointment API, Vite patient, doctor and laboratory integration, a disposable migration/API/Chromium runner and a caller-owned transaction option in the clinical order writer. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

## 8 December 2026

### VAULT-002 · Private medical document storage

- Added a tenant-scoped S3 adapter, KMS envelopes, scan quarantine, short-lived download grants and ciphertext backup/restore to the standalone PHR sandbox. Kept the existing clinical writer and legacy read formats. [Architecture](AAROGEN_VAULT_002_ARCHITECTURE.md).
- Rehearsed interrupted writes, transactional rollback, revocation during retrieval, restricted database access and separate-database restore using synthetic documents. [VAULT-002 security test report](AAROGEN_VAULT_002_SECURITY_TEST_REPORT.md) · [production review gates](AAROGEN_VAULT_002_PRODUCTION_READINESS.md).

### VAULT-002-VERIFY · Independent vault hardening

- Audited and hardened one-time document grants, structural file validation, signed scanner verdicts, patient-qualified RLS relationships, verified-doctor source ownership, KMS recovery approvals and resource limits. [Independent security audit](AAROGEN_VAULT_002_VERIFY_SECURITY_AUDIT.md) · [failure matrix](AAROGEN_VAULT_002_VERIFY_FAILURE_MATRIX.md) · [production isolation](AAROGEN_VAULT_002_VERIFY_PRODUCTION_ISOLATION.md).

### AUTH-004 · Authenticated branch operations in isolation

- Connected the standalone BRANCH-002 app to existing FastAPI sessions and added a read-only Nest comparison. [Existing auth audit](AAROGEN_AUTH_004_EXISTING_AUTH_AUDIT.md) · [design](AAROGEN_AUTH_004_BRANCH_AUTH_DESIGN.md) · [parity](AAROGEN_AUTH_004_FASTAPI_NESTJS_PARITY.md).
- Hardened all sandbox tables, audit transactions and summary privacy. Rehearsed the 19-revision migration lineage on an empty disposable database before the full regressions. [RLS](AAROGEN_AUTH_004_RLS_HARDENING.md) · [security matrix](AAROGEN_AUTH_004_SECURITY_TEST_MATRIX.md) · [regression report](AAROGEN_AUTH_004_REGRESSION_REPORT.md) · [production isolation](AAROGEN_AUTH_004_PRODUCTION_ISOLATION.md).

- Final verification recorded 100 Python passes, 32 Node passes and one failing independent clinical diagnostic. The existing alert feed could show an acknowledged alert as outstanding when its structured UUID was redacted. A production fix needs separate approval. [Run output and file inventory](AAROGEN_AUTH_004_REGRESSION_REPORT.md).

### BRANCH-001 · Branch authority and historical ownership

- Audited the existing FastAPI, Nest and PostgreSQL boundaries at revision `0019_numeric_health_ids`. Verified synthetic order, sample, billing, audit and signed-amendment relationships. [Schema audit](AAROGEN_BRANCH_001_EXISTING_SCHEMA_AUDIT.md).
- Proposed verified owner succession, explicit branch assignments, named clinical work, and restricted review of ambiguous historical origin. [Approval decisions D1–D8](AAROGEN_BRANCH_001_AUTHORIZATION_POLICY.md) · [role matrix](AAROGEN_BRANCH_001_ROLE_PERMISSION_MATRIX.md) · [legacy attribution](AAROGEN_BRANCH_001_LEGACY_RECORD_OWNERSHIP.md).
- Documented tenant-qualified relationships, revocation, API contracts and audit requirements. [Database and RLS proposal](AAROGEN_BRANCH_001_DATABASE_PROPOSAL.md) · [API proposal](AAROGEN_BRANCH_001_API_PROPOSAL.md) · [security review and approval record](AAROGEN_BRANCH_001_SECURITY_REVIEW.md).
- Added an isolated review mode and same-session regression. Six focused tests passed. The temporary model denied a removed branch and preserved the other branch. Real lab-membership removal returned 403 on the existing worklist. Production data and permissions were untouched. The project owner subsequently approved D1–D8 and clarified D5 for sandbox implementation. [Review runner](../backend-nest/test/run_parity.py) · [session regression](../backend/tests/test_branch_policy_review.py).

### AUTH-003 · Returning browser vaults

- Restored the two owner-bound X25519 public fields in the Nest profile and added narrowly scoped read grants. FastAPI and Nest validate stored metadata, accept the historical unpadded representation and preserve its spelling for cached clients. [Contract and source audit](AAROGEN_AUTH_003_VAULT_COMPATIBILITY_AUDIT.md).
- Updated browser vault adoption and backup unlocking, and made doctor key rotation recoverable across an interrupted enrollment response. FastAPI validates patient key enrollment and guards the synthetic report generator against accidental key replacement.
- Added a Chromium regression for legacy encrypted envelopes, uploaded backups, signed PDF access and doctor enrollment. Extended the existing doctor rotation test through re-sharing and decryption of the original report. The isolated runner checks role grants, both profile contracts and the proposed same-lab branch constraints. [Implementation](AAROGEN_AUTH_003_IMPLEMENTATION.md) and [test report](AAROGEN_TEST_REPORT.md).

## 7 December 2026

### AUTH-002 · Read-only session and tenant authorization

- Added the self-profile controller, DTO, credential validator, session guard, permission matrix and transaction-scoped tenant reader in `backend-nest/src/auth/`. Updated `src/app.ts` and `src/database.ts` for HTTP controls, read-only transactions and UTC timestamp parity.
- Added `backend-nest/prisma/auth-reader-grants.sql` for a dedicated reader's column privileges and updated the Nest package manifest and lockfile for JWT verification, cookie parsing and rate limiting.
- Added `backend-nest/test/auth.test.mjs` and `test/run_parity.py` and updated `test/health.test.mjs`. On a fresh PostgreSQL 18 instance, all 85 FastAPI and 30 Node tests passed, including session invalidation, legacy-card and recovery regressions and pooled RLS checks.
- Recorded the [source audit](AAROGEN_AUTH_PARITY_AUDIT.md), [implementation](AAROGEN_AUTH_002_IMPLEMENTATION.md), [session security](AAROGEN_AUTH_SESSION_SECURITY.md), [tenant authorization](AAROGEN_TENANT_AUTHORIZATION.md) and [test results](AAROGEN_TEST_REPORT.md). Updated the deployment guide, route map and work trackers. Production requests continue to use FastAPI.

### ID-001 · Permanent identity and recovery

- `backend/alembic/versions/0019_numeric_health_ids.py` backfills issued cards on their existing UUIDs, preserves printed references, adds checksum/uniqueness/immutability enforcement and records each mapping.
- `backend/app/services/health_id_v1.py`, `patient_id_service.py` and `backend/app/models/patient.py` implement the versioned numeric codec, collision retries, row locking and alias lookup.
- `backend/app/api/v1/patients.py`, `doctors.py`, `backend/app/services/otp_service.py`, `backend/app/schemas/patient.py` and `backend/aarogen_openapi.json` cover current and legacy inputs, numeric responses, verified-name/year recovery, generic recovery request responses and issuance auditing. `backend/app/core/logging.py` redacts card references.
- `frontend/src/components/PatientIdRecoveryForm.tsx`, `PatientIdRecoveryModal.tsx` and `frontend/src/app/patient/recover/page.tsx` share the verified-code and demographic challenge workflow, including requesting a fresh code for ambiguous households. The page retains portal/sign-in links and the modal retains its close/done controls.
- `frontend/src/features/doctor/components/DoctorFindPatientView.tsx` and `DoctorPatientRequestsView.tsx` describe the accepted card format. Existing lab intake and shared card UI consume the existing API field.
- `backend/tests/test_numeric_health_id.py`, `test_phase5_patient_identity.py`, `test_doctor_key_rewrapping.py`, `test_logging.py` and `backend/tools/verify_health_id_migration.py` exercise the changed identity contract, custody and migration behavior.
- `backend/tests/serve_browser_fixture.py` and `frontend/e2e/health-id-recovery.spec.ts` provide a test-only SMS mailbox and browser recovery scenario. `backend/.dockerignore` excludes the mailbox runner from the clinical service image. `frontend/e2e/medconnect-security.spec.ts` compares the issued number in the browser with the real API and QR payload.

### API-001 · First NestJS endpoint

- `backend-nest/package.json`, `package-lock.json`, `tsconfig.json`, `.gitignore`, `prisma.config.ts` and `prisma/schema.prisma` define the build and introspected PostgreSQL schema.
- `backend-nest/src/main.ts`, `app.ts`, `database.ts` and `health.ts` serve the isolated v1 health response and OpenAPI document using Prisma. `backend-nest/test/health.test.mjs` checks compatibility for live and unavailable PostgreSQL.
- Prisma introspection identified 16 RLS tables, database checks and expression indexes. Alembic remains the DDL owner.
- Pinned the transitive Effect dependency of Prisma configuration to 3.22.6 after the first npm audit. The final production dependency audits of both Node applications returned zero known vulnerabilities.

### AUD-001 · Audit and verification

- Added the existing project audit, compatibility map, architecture, migration and deployment guides, domain reference documents and phase/task trackers. Appended current outcomes to the existing test report.
- Fixed the four lint findings in `frontend/src/app/page.tsx`, `frontend/src/features/doctor/components/DoctorTestOrdersView.tsx`, `frontend/src/features/laboratory/services/laboratory.service.ts` and `frontend/src/features/laboratory/shared/LabInventoryResourcesQcView.tsx` by removing unused imports and one unused local error parser.
- Earlier implementation history remains in [LIMS delivery](LIMS_DELIVERY.md), the [older tracker](AAROGEN_IMPLEMENTATION_TRACKER.md) and prior dated reports.
