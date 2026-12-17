# AAROGEN remaining work

## Android delivery

ANDROID-001 is verified. ANDROID-002 passed software and emulator acceptance with synthetic delivery. Approve and test real SMS and SMTP receipt before production release. ANDROID-003 is next for the native patient app. [ANDROID-002 remaining work](AAROGEN_ANDROID_002_REMAINING_WORK.md) · [Android roadmap](AAROGEN_ANDROID_001_REMAINING_WORK.md)

## LAB-002-FINAL-CLOSURE · 10 December 2026

Closure extends the existing sandbox to assigned technician processing, branch QC, authorized signing, encrypted patient history and consent-bound doctor access. Production activation requires approved SOPs and separate clinical review. [Closure evidence](AAROGEN_LAB_002_FINAL_CLOSURE.md) · [Open items](AAROGEN_LAB_002_FINAL_REMAINING_WORK.md)

## LAB-002 · 10 December 2026

Continue LAB-002 with named clinical handoff, signed release, collector completion, delegated offering controls and privacy-reviewed booking statistics. The separate clinical, infrastructure and client milestones remain open. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

8 December 2026. Each row records a delivery boundary. The [changelog](AAROGEN_CHANGELOG.md) lists changes for completed tasks. “Pending” tests are acceptance criteria for the named task.

| ID / module | Priority / status | Task and files | API and database impact | Tests / outstanding issues | Dependencies |
| --- | --- | --- | --- | --- | --- |
| AUD-001 · Migration | P0 · TESTED | Audit the checkout, document ownership, map operation/model/page inventory. Files in `documentation/AAROGEN_*`. | 127 FastAPI operations, 34 Prisma models, 124 web page sources mapped. | Compared repository and live schema. Production inventory remains site-specific. | Isolated 0019 test database. |
| ID-001 · Identity | P0 · TESTED | Issue immutable numeric IDs, retain printed aliases, fix recovery, handle duplicate/retried issuance. Changes in Python identity services, models, APIs, tests and React recovery/card consumers. | Revision 0019; v1 registration/card/recovery/OTP/QR/lab intake/doctor consent. | Local migration, PostgreSQL, browser and API checks. Production-volume rehearsal and assisted reconciliation remain. | Revision 0018, single current writer, OTP and vetted identity evidence. |
| API-001 · NestJS | P0 · TESTED | Read-only health endpoint, introspected Prisma schema, Swagger and HTTP tests in `backend-nest/`. | Separate `GET /api/v1/health` and `/openapi.json`. Same DB schema; Alembic owns DDL. | Live/degraded responses tested. No clinical route has changed owner. | Node 24, PostgreSQL and a restricted database connection. |
| AUTH-002 · NestJS authorization | P0 · TESTED | Read-only profile, live session guard and transaction-scoped tenant reader. [Implementation](AAROGEN_AUTH_002_IMPLEMENTATION.md). | Separate Nest `GET /api/v1/auth/me` and column grants on four existing tables. | 85 FastAPI and 30 Node tests passed on isolated PostgreSQL, including revocation, expiry, role parity, RLS and pool reuse. | API-001 and current FastAPI issuer. |
| AUTH-003 · Browser session compatibility | P0 · TESTED (isolated) | [Returning vaults and signed reports](AAROGEN_AUTH_003_IMPLEMENTATION.md). | Both profiles return validated, owner-bound X25519 metadata. Additional column grants only. | Chromium exercised old patient/doctor envelopes, backup restoration and key rotation. Report ciphertext and signatures survived the authorized re-share. | AUTH-002 and the current browser vault flow. |
| BRANCH-001 · Branch assignment policy | P1 · APPROVED FOR SANDBOX | [Approved D1–D8](AAROGEN_BRANCH_001_AUTHORIZATION_POLICY.md), including the project owner's D5 clarification. | Explicit site assignment, wholly unpaid invoice, mandatory reason and permanent void audit. | [Approval record](AAROGEN_BRANCH_001_SECURITY_REVIEW.md). | Separate production decision. |
| BRANCH-002 · Sandbox implementation | P1 · VERIFIED IN ISOLATION | Reviewed the standalone FastAPI branch workflows. | Sandbox schema and application factory. | [BRANCH-002 verification](AAROGEN_BRANCH_002_VERIFY_SECURITY_REPORT.md). | Subsequent session and RLS work tracked in AUTH-004. |
| AUTH-004 · Branch-aware session integration | P1 · SANDBOX INDEPENDENT REVIEW | Existing authenticated sessions, per-operation grants and Nest read parity. | Forced tenant RLS, append-only audit and privacy-controlled publication. | [Actual runs and limitations](AAROGEN_AUTH_004_REGRESSION_REPORT.md) and [security tests](AAROGEN_AUTH_004_SECURITY_TEST_MATRIX.md). | Operational attestation and publication governance, migration-graph reconciliation and separate production approval. |
| PHR-001 · Longitudinal PHR foundation | P1 · SANDBOX TESTED | Normalized PHR timeline, lab/doctor record linking, encrypted patient uploads, consent & forced RLS in `backend/app/phr/`. | Isolated `phr_sandbox` schema; zero production router/table changes. | [Test report](AAROGEN_PHR_001_TEST_REPORT.md) and [production readiness](AAROGEN_PHR_001_PRODUCTION_READINESS.md). | Production migration, VAULT-002 provider acceptance and separate cutover approval. |
| Clinical alert acknowledgement | OPEN · SEPARATE APPROVAL REQUIRED | Preserve the structured alert reference from acknowledgement to feed lookup. | Existing clinical writer and audit paths require a separately reviewed correction. | [Sandbox diagnostic and regression report](AAROGEN_AUTH_004_REGRESSION_REPORT.md). | Clinical and audit code owner. |
| ID-002 · Identity operations | P0 · NOT_STARTED | Rehearse 0019 on a protected representative restore; implement an audited assisted reconciliation workflow for unresolved evidence. | Preserve both IDs, historical links and all audit rows. | Pending lock/WAL sizing, inventory comparison, retry rehearsal and operator sign-off. | Deployment backup, recovery keys and authorized operator. |
| WEB-001 · Vite | P1 · FOUNDATION TESTED | React + TypeScript + Vite foundation, branding, cookie/CSRF single-flight auth, PHR UI primitives, and role-aware Patient/Doctor/Lab portals in `frontend-vite/`. | Consumes existing authorized `/api/v1/*` paths; no new writer; unmounted PHR/Branch routes handled gracefully. | [Test report](AAROGEN_WEB_001_TEST_REPORT.md): `typecheck`, `lint`, `vite build`, and 11 Vitest tests passed. Full encrypted-vault/E2E parity with Next.js remains in Phase 2. | AUTH-002; approved route ownership. |
| WEB-002 · Patient Portal | P1 · CRYPTO INTEGRATED | Complete Patient Portal pages in `frontend-vite/src/pages/patient/`, `SecureDocumentViewerModal.tsx`, and X25519/Ed25519/SHA-256 `EncryptedReportViewerModal.tsx`. | Consumes `/patients/me/*`, `/patients/reports/{id}/encrypted`, `/consent/*`, `/laboratories`, and planned `/phr/patients/*`; zero fabricated data. | [WEB-002-INTEGRATION test report](AAROGEN_WEB_002_INTEGRATION_TEST_REPORT.md): 7 files, 31 Vitest tests passed. Blocked on PHR-001/VAULT-002 prod mount, PostgreSQL server utilities for `run_parity.py`, and LAB-002 slots. | WEB-001, PHR-001, VAULT-002 production mount. |
| LAB-002 · Catalog and booking | P1 · NOT_STARTED | Add branch-specific test availability, slots and cancellation policy. | Branch and slot model, tenant/branch authorization, race-safe booking API. | Pending competing reservations and isolation tests. | Staff assignments, scheduling policy, catalog data. |
| CLIN-002 · Clinical migration | P1 · NOT_STARTED | Port scoped reads, then patient, doctor, lab intake, sample, result and signing transactions. | One method/path and writer switch at a time. | Pending real-data-shape, state-transition, consent and audit parity on fixtures. | AUTH-002, ID-001, routing plan. |
| VAULT-002 · Private medical documents | P0 · CONDITIONAL SANDBOX PASS | Versioned envelopes, tenant-scoped storage, one-time grants, structural validation, scan quarantine and consent-gated release. | Standalone PHR app and isolated sandbox outbox with forced RLS. | [Independent security audit](AAROGEN_VAULT_002_VERIFY_SECURITY_AUDIT.md) and [failure matrix](AAROGEN_VAULT_002_VERIFY_FAILURE_MATRIX.md). | Credentialed private S3/KMS, functioning scanner, provider retention acceptance, final PostgreSQL rerun after hardening and separate production approval. |
| GATE-002 · Gateway | P1 · NOT_STARTED | Verify device identity, unit mapping, retries and reconciliation; finish real-device acceptance. | Authenticated device ingest and idempotency records. | Pending duplicate-after-ack-loss, QC hold and physical-device checks. | Vendor protocol, analyzer and printer. |
| BIL-002 · Finance | P1 · NOT_STARTED | Implement authorized refunds and provider settlement. | Immutable refund/reconciliation records and transactional APIs. | Pending concurrent retries, totals and provider sandbox tests. | Payment provider credentials for live acceptance. |
| MSG-002 · Delivery | P1 · NOT_STARTED | Build a release-triggered outbox, verified-contact/preferences checks and receipt reconciliation. | Tenant-context jobs; provider callbacks and bounded retries. | Pending failure, revocation and real delivery tests. | Provider sandbox and approved templates. |
| OPS-002 · Ancillary portals | P2 · NOT_STARTED | Complete supplier, printing and platform-admin backend workflows behind existing pages. | Dedicated permissions, persistence and audit per workflow. | Pending role, tenant and end-to-end tests. | Product contracts, AUTH-002. |
| MOBILE-001 / DESK-001 · Clients | P1 · NOT_STARTED | Flutter patient app and Tauri lab desktop app. | Shared clinical API, secure sessions, no independent clinical database. | Pending Flutter tests, signed builds, device and printer testing. | Stable API, Vite desktop shell, devices and signing credentials. |
| REL-001 · Release | P0 · BLOCKED | Rehearse restore, run deployment security/acceptance tests, then switch approved routes. | Deployment configuration and traffic routing. | Pending production-equivalent recovery, legal/clinical sign-off and installed-client acceptance. | Deployment environment, credentials, hardware and release approval. |

The next branch decision is independent review of the isolated [AUTH-004 results](AAROGEN_AUTH_004_REGRESSION_REPORT.md). Production activation and profile cutover require separate approval.


## ANDROID-004 | 12 December 2026

The tested development build is 0.4.0+5. Track [clinical, security and device gaps](AAROGEN_ANDROID_004_REMAINING_WORK.md) separately from the [implemented contracts](AAROGEN_ANDROID_004_API_MATRIX.md). The next proposed milestone is CLINICAL-004 for reviewed server-side clinical document and signing requirements. Production release and clinical activation remain blocked.


## ANDROID-005 | 12 December 2026

See [remaining Android and laboratory work](AAROGEN_ANDROID_005_REMAINING_WORK.md). Clinical and operational approvals, physical devices, full browser authoring, real hardware, production infrastructure and independent security review are outstanding. CLINICAL-005 is recommended for laboratory report amendment governance. Keep workstation-only review, sign and release restrictions. Do not enable the production clinical flows.


## CLINICAL-005 | 12 December 2026

Review the [clinical release gates](AAROGEN_CLINICAL_005_REMAINING_WORK.md) before any activation. Clinical SOPs, professional validation, infrastructure, independent security review, multilingual clinical PDF validation, physical-device testing, providers, privacy/legal and explicit authorization remain open. Recommend ANDROID-006 next. No production approval.


## ANDROID-006 | 13 December 2026

See AAROGEN_ANDROID_006_REMAINING_WORK.md. Provider, independent security, operational, clinical and production gates remain. Recommend ANDROID-007 for performance and physical devices. No work started on that milestone.
