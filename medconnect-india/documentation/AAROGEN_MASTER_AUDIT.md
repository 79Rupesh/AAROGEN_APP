# AAROGEN Master Repository Audit

**Phase:** A — repository audit and baseline assessment only  
**Audit date:** 3 December 2026  
**Method:** Read-only source/configuration inspection, Python compilation, pytest collection, frontend production-build compilation, and static route/API comparison. No application source files were modified during this audit.

## Scope and baseline

The repository contains 683 relevant non-generated files: 226 TSX files, 88 Python files, 10 backend models, 10 API routers, 10 Alembic revisions, 118 frontend pages, 71 discoverable backend tests, a lab gateway, and Docker/Nginx material. The clinical core is materially ahead of supplier, printing-partner, and platform-admin surfaces.

`Verified` means directly observed. `Risk / unverified` requires a configured environment or external service.

## Verified findings

| ID | Exact path(s) | Current status | Problem / impact | Severity | Recommended correction | Dependencies | Required verification |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A-01 | `infrastructure/docker/postgres/01-init-roles.sql:13,26` | Implemented insecurely | Literal database passwords are committed in the SQL bootstrap script. | Critical | Remove literals; inject secrets at deployment and rotate exposed values. | Secret manager, PostgreSQL provisioning | Secret scan and fresh deployment. |
| A-02 | `backend/app/services/storage.py:8-9,31-32`; `infrastructure/docker/docker-compose.yml` | Incomplete | Encrypted reports use container-local disk; no persistent volume/object store, backup, retention or multi-instance coordination. | High | Use private durable object storage with KMS/encryption, integrity metadata, retention and recovery. | Storage/KMS, migration plan | Restart/scale, access-control, integrity and restore tests. |
| A-03 | `backend/app/models`; `backend/app/api/v1/router.py`; `frontend/src/lib/api/endpoints.ts:55-82` | Missing backend | Supplier and printing endpoints are declared in frontend contract but no matching router, model, schema or migration exists. Services only retrieve laboratories/reset passwords. | High | Design supplier/printing bounded contexts, migrations, tenant authorization and APIs. | Product contracts | Contract plus cross-tenant negative tests. |
| A-04 | `frontend/src/app/admin/subscriptions/page.tsx:10`; `frontend/src/features/platform-admin`; `backend/app/api/v1/router.py` | Incomplete | Admin UI includes organization, support, audit, users, subscriptions and compliance pages without a dedicated platform-admin API/model/router; subscriptions explicitly reports missing backend. | High | Create platform-only APIs with separate permissions and immutable audit logging. | Governance rules | Role-denial, audit-event and E2E admin tests. |
| A-05 | `frontend/src/features/doctor/components/DoctorClinicalNotesView.tsx`, `DoctorDiagnosisView.tsx`, `DoctorPrescriptionsView.tsx`, `DoctorConsultationsView.tsx`, `DoctorTestOrdersView.tsx`; `backend/app/api/v1/doctors.py:70-806` | Incomplete | Doctor UI exposes notes, diagnosis, prescriptions, consultations and test-order functions; backend implements profile/key/consent/report/notification flows only. | High | Add attributable clinical models/APIs with verified-doctor and consent checks. | Clinical governance, migrations | Contract, author-attribution and revoked-consent tests. |
| A-06 | `frontend/src/features/patient/components/PatientProfileView.tsx:28-31`; `backend/app/api/v1/patients.py` | Incomplete | Patient profile editing and photo upload are explicitly unavailable; the proposed APIs do not exist. | Medium | Implement profile/photo APIs, validation and protected storage. | Privacy/data policy, storage | Authenticated update/upload/denial tests. |
| A-07 | `frontend/src/components/PatientIdRecoveryModal.tsx:15`; `frontend/src/app/(auth)/register/page.tsx:39`; `frontend/src/app/patient/recover/page.tsx:19` | Verified defect | These pages independently default to `127.0.0.1`, unlike the shared API client; a production build may call the visitor's localhost. | High | Centralize API-base resolution and enforce same-origin production fallback. | Frontend build config | Browser network test through Nginx. |
| A-08 | `frontend/e2e/medconnect-security.spec.ts:3,5,53,94`; `frontend/public/manifest.webmanifest` | Stale tests | E2E assertions retain MedConnect branding and expect manifest name `MedConnect India`; current manifest is AAROGEN. | Medium | Update fixtures/labels/API base and expected metadata. | Playwright environment | Run suite in CI. |
| A-09 | `README.md`; `.env.example:2`; `frontend/package.json:2`; `frontend/src/components/PublicFooter.tsx:38`; `backend/app/services/report_generator.py:146,259`; `backend/app/services/patient_id_service.py`; `lab-gateway/*`; `infrastructure/docker/*` | Incomplete rebrand | Static scan found 115 MedConnect references across live UI, reports, QR issuer, gateway labels, docs and deployment names. | Medium | Inventory internal IDs vs customer copy, then rebrand customer-facing content coherently. | Original brand/legal copy | Search regression allowlist and PDF/QR/UI review. |
| A-10 | `frontend/public/branding/` (absent); `frontend/public/icons/` | Missing assets | Required logo package is absent. Icon directory has only three PNGs; no favicon, maskable variants, source logo or SVGs. | Medium | Obtain original logo source and generate faithful brand/icon assets. | Authoritative source image | Asset dimensions/transparency and manifest/browser checks. |
| A-11 | `frontend/src/app/contact/page.tsx`; `frontend/src/components/PublicFooter.tsx:38` | Inconsistent | Contact page avoids unverified contact data, while footer still displays `support@medconnect.in`; no ticket workflow exists. | Medium | Approve official contact data and implement ticket workflow, or remove unsupported claims. | Support owner/process | Link/form/API tests and content approval. |
| A-12 | `backend/alembic/env.py:31-32`; `backend/app/main.py:5`; `backend/app/core/database.py:7` | Maintenance/deployment issue | Alembic has localhost/port-5433 fallback; Windows event-loop policy emits Python 3.16 deprecation warnings. | Low | Remove machine-specific migration fallback; update event-loop handling. | CI/Python version policy | Migration config test and warning-free collection. |
| A-13 | `frontend/package.json:6-8`; `frontend/next.config.mjs:6-8` | Quality gate absent | `next lint` is obsolete and build skips linting. | Medium | Add ESLint CLI/configuration and CI lint/typecheck gates. | ESLint migration | `npm run lint` in CI. |
| A-14 | `documentation/`, `frontend/*_AUDIT.md`, `README.md:95,101` | Documentation drift | Many prior reports retain MedConnect status/claims; README uses non-portable `file:///D:/...` links. | Low | Establish one doc index, archive superseded reports and use repo-relative links. | Product review | Markdown-link and doc/API consistency checks. |

## Risks and unverified assumptions

| ID | Area | Risk / why unverified | Required verification |
| --- | --- | --- | --- |
| R-01 | Docker deployment | Docker CLI is unavailable; Compose parse/build, health checks, Nginx routing and container permissions were not executed. | Build and smoke test in CI. |
| R-02 | Migrations/RLS | Revisions and RLS tests exist, but no disposable PostgreSQL server was provisioned. | Apply migrations and run complete pytest suite. |
| R-03 | External integrations | SMS, NMC/HPR, analyzers, printing and object storage are not configured/proven. | Sandbox integration tests with non-production credentials/devices. |
| R-04 | Accessibility/responsiveness | Responsive styles exist but requested viewport, keyboard and screen-reader checks were not run. | Playwright/axe checks at 320–1920px. |
| R-05 | Existing `.env` | `.env` exists and is ignored; contents were not exposed or inspected. | Authorized secret-manager review. |

## Confirmed implemented foundation

Authentication, CSRF-aware cookies, sessions, patient identity/recovery, consent, encrypted reports, laboratory catalog/orders/results/signing, inventory and QC routes are present. Alembic/RLS-oriented migrations, lab-gateway parsers/buffer/spooler, and 71 discoverable backend tests are present. Page existence is not treated as workflow completion.

