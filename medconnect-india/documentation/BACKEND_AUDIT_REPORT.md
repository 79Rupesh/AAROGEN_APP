# AAROGEN Backend Audit Report

**Updated:** 5 December 2026  
**Evidence standard:** a feature is only marked runtime-verified when it was exercised by the current local suite. External systems and PostgreSQL restricted-role RLS remain separate integration checks.

## Runtime evidence

- Backend: `python -m pytest -q --tb=short` — **69 passed, 2 skipped**.
- Frontend: `npm run build` — **passed**; 121 static routes generated and TypeScript validation completed.
- The two skipped tests are direct PostgreSQL RLS tests. They require `RLS_TEST_DATABASE_URL` for the restricted `medconnect_app_user` role. They fail closed as skipped when that isolated database is not reachable; they are never counted as passed.

## Module traceability

| Module | Router / implementation | Status | Evidence / limitation |
| --- | --- | --- | --- |
| Authentication and sessions | `backend/app/api/v1/auth.py`, `services/auth_service.py` | Runtime verified | Registration, login failure handling, lockout and refresh-token-reuse coverage passed. Production SMS/credential configuration remains external. |
| Tenant authorization | `backend/app/api/deps.py`, `core/database.py` | Runtime verified; DB-RLS integration pending | Membership/RBAC denial scenarios passed. Direct restricted-role RLS and pooled-connection checks require `RLS_TEST_DATABASE_URL`. |
| Patient identity and recovery | `api/v1/patients.py`, `services/patient_id_service.py`, `services/otp_service.py` | Runtime verified | Identity, OTP and encrypted-record tests passed. Live SMS delivery is not verified. |
| Clinical workflow | `api/v1/diagnostics.py` | Runtime verified | Catalog, order, collection, ingest, technician review, pathologist verification and signing workflow passed under distinct roles. |
| Consent and doctor portal | `api/v1/consent.py`, `api/v1/doctors.py` | Runtime verified | Consent lifecycle, revocation, break-glass refusal without verified NMC/HPR service, doctor capsules and report access tests passed. |
| Inventory and QC | `api/v1/inventory.py`, `api/v1/qc.py` | Runtime verified | Reagent lifecycle and QC/Westgard coverage passed. Concurrent database locking requires PostgreSQL integration verification. |
| Cryptography and reports | `core/crypto.py`, `services/report_generator.py` | Runtime verified | AES-GCM, X25519 capsule, Ed25519 signature and report-hash tests passed. Durable object storage/KMS is not implemented. |
| Lab gateway | `lab-gateway/` | Runtime verified at parser/buffer level | ASTM, HL7, SQLite durable buffer and ZPL tests passed. No physical analyzer was connected. |
| Supplier / printing portals | frontend feature modules only | Missing backend | No router, models, migration or authorization boundary exists; UI correctly labels these as unavailable. |
| Platform administration | frontend admin feature modules only | Partial / missing backend | No dedicated server-side admin API/model boundary exists for most displayed functions. |
| Deployment | Docker, Nginx and compose configuration | Unverified | Docker/Compose was not run in this environment. |

## Corrections made in this audit pass

1. Aligned clinical and inventory workflow tests with the real RBAC matrix rather than broadening clinical permissions to satisfy a fixture.
2. Made root/health branding assertions configuration-driven to support the active AAROGEN product name.
3. Added a bounded, explicit restricted-role RLS test fixture. It uses `RLS_TEST_DATABASE_URL` when supplied and reports an explicit skip if the disposable integration database is unavailable.
4. Verified that the Windows selector event-loop compatibility guard must remain: the installed Psycopg async driver rejects the default Proactor event loop. The deprecation warning is therefore a known dependency/runtime compatibility limitation, not suppressed at the cost of a working backend.

## Production blockers and required next actions

1. Provision disposable PostgreSQL 16 with migrations applied, a restricted `medconnect_app_user`, and `RLS_TEST_DATABASE_URL`; run the two skipped RLS tests in CI.
2. Replace local report storage with approved private object storage, retention, backup/restore and integrity monitoring.
3. Remove committed bootstrap password literals and provision DB credentials through a secret manager; rotate any exposed development passwords.
4. Implement supplier, printing-partner and platform-admin APIs only after product data, permission and retention requirements are approved. These are not safely inferable from placeholder UI text.
5. Configure and test a real SMS provider and NMC/HPR verification boundary before enabling production OTP delivery or emergency break-glass access.

This report does not claim HIPAA, NABL, ISO 15189 or production certification.
