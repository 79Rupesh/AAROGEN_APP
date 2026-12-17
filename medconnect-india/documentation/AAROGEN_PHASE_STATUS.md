# AAROGEN phase status

## ANDROID-003 · 11 December 2026

**PARTIAL.** The patient app can use sandbox booking, existing records, consent and the vault. Android verified home reservation, idempotent retry, move, cancellation and signed PDF opening and cleanup with a browser-created backup. The PHR picker and main application consent flows still need dedicated device acceptance. Production remains blocked pending provider, infrastructure, independent security and clinical approvals. [Implementation report](AAROGEN_ANDROID_003_IMPLEMENTATION_REPORT.md)

## ANDROID-002 · 10 December 2026

**PARTIAL overall.** Native phone enrollment, recovery, session security and the signed debug APK passed sandbox and Android emulator acceptance. Approved live carrier and SMTP delivery testing remain pending. [Verification](AAROGEN_ANDROID_002_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_002_APK_BUILD.md)

## ANDROID-001 · 10 December 2026

**VERIFIED** for the native Flutter foundation and debug APK. The signed package displayed on the API 37 emulator, three device tests passed and the disposable native-bearer contract passed. Clinical workflows and production acceptance follow the later Android milestones. [Verification](AAROGEN_ANDROID_001_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_001_APK_BUILD.md)

## LAB-002-FINAL-CLOSURE · 10 December 2026

Closure extends the existing sandbox to assigned technician processing, branch QC, authorized signing, encrypted patient history and consent-bound doctor access. Production activation requires approved SOPs and separate clinical review. [Closure evidence](AAROGEN_LAB_002_FINAL_CLOSURE.md) · [Open items](AAROGEN_LAB_002_FINAL_REMAINING_WORK.md)

## LAB-002 · 10 December 2026

LAB-002 is PARTIALLY IMPLEMENTED in the sandbox. The standalone FastAPI service and Vite lab002 mode have a verified booking-to-intake path. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

Snapshot dated 8 December 2026. Status is for the approved target architecture. The existing clinical implementation and its evidence are tracked separately.

| Phase | Status | Evidence and exit condition |
| --- | --- | --- |
| 0. Audit | TESTED | Current repository, API inventory, schema, portal routes, tests and uncommitted dependencies reviewed. |
| 1. Migration design | IMPLEMENTED | [Stage plan](AAROGEN_TECHNOLOGY_MIGRATION_PLAN.md) and [compatibility map](AAROGEN_API_MIGRATION_MAP.md). Production routing approval is pending. |
| 2. Vite web | IMPLEMENTED · TESTED | [WEB-001](AAROGEN_WEB_001_TEST_REPORT.md) React + TypeScript + Vite foundation in `frontend-vite/` (`tsc --noEmit`, `eslint`, `vite build`, and 11 Vitest tests passed). Existing Next.js portals remain intact in `frontend/` until full clinical parity cutover. |
| 3. NestJS | IN_PROGRESS | Readiness, live sessions, lab permissions and pooled RLS passed isolated PostgreSQL tests. [Returning browser vaults](AAROGEN_AUTH_003_IMPLEMENTATION.md) opened real signed reports. Production cutover and clinical parity remain. |
| 4. Database and identity | VERIFIED (SANDBOX / DISPOSABLE) | [BACKEND-001](AAROGEN_BACKEND_001_MIGRATION_AUDIT.md) repaired `0011_sync_model_columns.py` lineage onto `0019_numeric_health_ids` (single linear head across 20 revisions). `run_parity.py --branch-review` (`6/6` pytest, `16` forced RLS tables, `17` policies), `run_parity.py --vault002` (`98/98` pytest), and disposable PostgreSQL 18.4 upgrade/downgrade/`pg_dump`-restore/non-superuser RLS checks passed. Production cutover and Prisma DDL ownership remain open. |
| 5. Patient | VERIFIED FOR SANDBOX TESTING (HARDENED) | [WEB-002-HARDENING](AAROGEN_WEB_002_HARDENING_AUDIT.md) ported compatible PBKDF2/AES-GCM X25519 keystore (`keystore.ts`) and strict scannable Digital Card QR (`healthCardQr.ts`) into `frontend-vite/` (`39/39` Vitest, `98/98` PostgreSQL 18.4 `run_parity.py --vault002`). Production approval remains blocked on PHR-001/VAULT-002 router mount, `LAB-002` booking slots, and KMS/S3/AV/backup readiness ([Production Readiness](AAROGEN_WEB_002_PRODUCTION_READINESS.md)). |
| 6. Doctor | VERIFIED FOR SANDBOX TESTING (CONTRACT FIXED) | [WEB-003-FIX](AAROGEN_WEB_003_FIX_AUDIT.md) removed `/patients/lookup` mismatch from `DoctorPatientsPage.tsx`, aligned `POST /doctors/consent-requests` (`1–720h`), and passed `51/51` Vitest + `98/98` PostgreSQL 18.4 `run_parity.py --vault002`. Remaining blockers are missing appointment/diagnosis-catalog/Ed25519 Rx signing APIs and PHR/VAULT router mount ([Fix Remaining Work](AAROGEN_WEB_003_FIX_REMAINING_WORK.md)). |
| 7. Lab administration and reception | VERIFIED WITH LIMITATIONS (BRANCH-003 SANDBOX) | [BRANCH-003](AAROGEN_BRANCH_003_AUDIT.md) added branch directory/lifecycle/site-verification/audit-history, pathologist assignment revocation, handoff listing, D6 legacy attribution resolution, Alembic migration `0020_branch_sandbox_schema`, and `frontend-vite/` `<BranchDirectoryCard />` integration (`62/62` Vitest, `98/98` `run_parity.py --vault002`, `6/6` `run_parity.py --branch-review`, `6/6` `BRANCH-002` + `BRANCH-003` PostgreSQL 18.4 pytest). Production routes remain unmounted per D8 ([Remaining Work](AAROGEN_BRANCH_003_REMAINING_WORK.md)). |
| 8. Technician and pathologist | VERIFIED WITH LIMITATIONS | [WEB-004-VERIFY](AAROGEN_WEB_004_VERIFY_AUDIT.md) fixed `results/review`, `results/verify`, `qc/runs`, `recipient`, and binary `verified-pdf` contracts (`60/60` Vitest, `98/98` `run_parity.py --vault002`). Pathologist Ed25519 keystore backup UX and live browser-to-DB E2E signing remain open ([Verify Pathologist](AAROGEN_WEB_004_VERIFY_PATHOLOGIST.md)). |
| 9. Finance and catalog | IN_PROGRESS | Existing invoicing, collections and reference intervals. Refund/settlement and branch-specific workflow remain. |
| 10. Analyzer and QC | IN_PROGRESS | Parser, buffer, QC and result processing have tests. Device acceptance and server-side reconciliation remain. |
| 11. Vault, consent, signatures and delivery | IN_PROGRESS · INDEPENDENT SANDBOX REVIEW | One-time grants, structural validation, signed scan responses, patient-qualified RLS, failure injection and restore checks exercised. [Independent audit](AAROGEN_VAULT_002_VERIFY_SECURITY_AUDIT.md). Credentialed storage/KMS, live scanning and delivery remain open. |
| 12. Flutter Android | NOT_STARTED | Requires a stable mobile authentication and document contract. |
| 13. Tauri Windows | NOT_STARTED | Depends on the shared Vite shell and Windows printing/security decisions. |
| 14. Integration acceptance | VERIFIED (SANDBOX / DISPOSABLE) | [AUTH004-REGRESSION-001](AAROGEN_AUTH004_REGRESSION_001_TEST_REPORT.md) resolved the `CRITICAL_ALERT_ACK` UUID redaction bug and passed `run_parity.py --auth004` (`162 passed, 31 skipped` Python, `1/1` `auth004_clinical_diagnostic.py`, `32/32` NestJS parity), `run_parity.py --branch-review` (`6/6`), and `run_parity.py --vault002` (`98/98`). Native, hardware, and production cutover acceptance remain. |
| 15. Deployment | BLOCKED | Requires compatible release build, representative restore, deployment credentials, TLS and approved cutover. |

Task-level details are in [the remaining-work tracker](AAROGEN_REMAINING_WORK.md).


## ANDROID-004 | 12 December 2026

Phases 0 through 17 are recorded in [the milestone report](AAROGEN_ANDROID_004_CLOSURE.md). Software implementation, isolated security verification and emulator acceptance are VERIFIED WITH LIMITATIONS. Physical-device acceptance is NOT EXECUTED. Production release is BLOCKED. Missing or restricted clinical workflows remain listed in [the feature status](AAROGEN_ANDROID_004_REMAINING_WORK.md).


## ANDROID-005 | 12 December 2026

Software, clinical sandbox and Android emulator acceptance VERIFIED WITH LIMITATIONS. Security verification PARTIAL. Physical device NOT EXECUTED. Production BLOCKED. No release publication. Preserved 0026_clinical_004 and prior verified APKs. See [closure](AAROGEN_ANDROID_005_CLOSURE.md) for role boundaries, exact evidence and follow-up work.


## 12 December 2026 | CLINICAL-005 | VERIFIED WITH LIMITATIONS

The isolated FastAPI booking service now supports reasoned correction, immutable drafts and issued versions, independent clinical review, QC revalidation, workstation Ed25519 signing, patient and consent-bound Doctor access, withdrawal and a wrong-identity hold. In-app notices are filtered on every refresh. A real Chromium and Android emulator journey exercised both encrypted PDF versions. The separately verified com.aarogen.health 0.7.0+8 debug package passed the installed staff check. See [A-Z closure](AAROGEN_CLINICAL_005_CLOSURE.md), [test report](AAROGEN_CLINICAL_005_TEST_REPORT.md) and [remaining work](AAROGEN_CLINICAL_005_REMAINING_WORK.md). Physical device NOT EXECUTED. Production BLOCKED. No real data, production activation or external delivery.


## ANDROID-006 | 13 December 2026 | VERIFIED WITH LIMITATIONS in the isolated development environment. com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. 71 Flutter, 8 notification and 3 CLINICAL-005 tests passed. The native Patient V1/V2 integration and installed staff smoke passed. External delivery and production BLOCKED. Physical acceptance NOT EXECUTED. See AAROGEN_ANDROID_006_CLOSURE.md.
