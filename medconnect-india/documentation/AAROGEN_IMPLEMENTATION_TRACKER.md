# AAROGEN Implementation Tracker — Baseline

## ANDROID-003 · 11 December 2026

**PARTIAL.** Native Flutter patient workspace, Health Card, branch catalog, appointment management, records, consent, report keys and secure document access are implemented. The emulator verified the LAB-002 home booking lifecycle and native signed report pipeline. Follow-up acceptance covers main FastAPI consent, PHR documents, native first key enrollment and the QR scanner round-trip. [Implementation](AAROGEN_ANDROID_003_IMPLEMENTATION_REPORT.md) · [Remaining work](AAROGEN_ANDROID_003_REMAINING_WORK.md)

## ANDROID-002 · 10 December 2026

**PARTIAL.** Android verification and recovery, provider-safe receipt handling, live session revocation and server-driven workspaces passed disposable FastAPI and emulator tests. The signed debug artifact was installed and hash-verified. Live provider receipt evidence remains open. [Implementation](AAROGEN_ANDROID_002_IMPLEMENTATION.md) · [Remaining work](AAROGEN_ANDROID_002_REMAINING_WORK.md)

## ANDROID-001 · 10 December 2026

**VERIFIED.** The native Flutter foundation is implemented in `apps/android/`. Flutter analysis, 13 unit/widget tests, three Android device tests and the live Dart native-bearer lifecycle passed. The debug APK was signed, installed and displayed on the API 37 emulator. [Architecture](AAROGEN_ANDROID_001_ARCHITECTURE.md) · [Verification](AAROGEN_ANDROID_001_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_001_APK_BUILD.md)

## LAB-002-FINAL-CLOSURE · 10 December 2026

Closure extends the existing sandbox to assigned technician processing, branch QC, authorized signing, encrypted patient history and consent-bound doctor access. Production activation requires approved SOPs and separate clinical review. [Closure evidence](AAROGEN_LAB_002_FINAL_CLOSURE.md) · [Open items](AAROGEN_LAB_002_FINAL_REMAINING_WORK.md)

## LAB-002 · 10 December 2026

LAB-002 delivered isolated directory, branch offers, scheduling, patient bookings and reception intake. The browser covered collection and payment. Signed release for a newly booked order, field collection and production integration remain outstanding. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

| Domain | UI | API/data | Authorization/persistence | Baseline status | Blocking finding |
| --- | --- | --- | --- | --- | --- |
| Public website | Present | No contact-ticket flow | N/A | Partial | A-09, A-11 |
| Patient identity/recovery | Present | Present | Present in code/tests | Substantial; environment unverified | R-02, R-03 |
| Patient profile/photo | Present with unavailable banner | Missing | Missing | Incomplete | A-06 |
| Consent/reports | Present | Present | Consent/key-capsule controls present | Substantial; environment unverified | A-02, R-02 |
| Doctor profile/keys/consent/reports | Present | Present | Present in code | Substantial; environment unverified | R-02 |
| Doctor clinical actions | Present | Missing | Missing | Incomplete | A-05 |
| Lab registration/order/result/signing | Present | Present | Role/RLS code exists | Substantial; environment unverified | R-02 |
| Inventory/QC | Present | Present | Role/RLS code exists | Substantial; environment unverified | R-02 |
| Supplier portal | Present | Missing | Missing | Incomplete | A-03 |
| Printing partner portal | Present | Missing | Missing | Incomplete | A-03 |
| Platform administration | Present | Mostly missing | Missing dedicated boundary | Incomplete | A-04 |
| Brand assets/rebrand | Partial | N/A | N/A | Incomplete | A-09, A-10 |
| Production deployment | Config present | Unverified | Hard-coded DB passwords | Blocked | A-01, A-02, R-01 |
| Automated testing | 71 backend tests discoverable; E2E present | Environment-dependent | E2E stale | Partial | A-08, A-13, R-02 |

No implementation work is authorized by this tracker.

## VAULT-002 milestone update · 8 December 2026

The private medical document API and database changes are ready for sandbox review. PHR ownership, laboratory source checks, one-time scoped grants, structural validation, encrypted storage, key rotation, quarantine and recovery have executable coverage. Provider validation, the final post-hardening PostgreSQL rerun and clinical deployment approval remain open. [Independent security audit](AAROGEN_VAULT_002_VERIFY_SECURITY_AUDIT.md) · [failure matrix](AAROGEN_VAULT_002_VERIFY_FAILURE_MATRIX.md) · [production isolation](AAROGEN_VAULT_002_VERIFY_PRODUCTION_ISOLATION.md).

## WEB-002-FINAL-VERIFY milestone update · 9 December 2026

Final independent Patient Portal audit completed (`VERIFIED FOR SANDBOX TESTING`). `frontend-vite` (`31/31` Vitest, `typecheck`, `lint`, `build`), Next.js `frontend/` (`tsc --noEmit`, `lint`), Playwright (`39` viewport/a11y checks across `375x812`, `768x1024`, `1280x800`), and PostgreSQL 18.4 `run_parity.py --vault002` (`98/98` passed) all succeeded. Production cutover remains blocked on PHR/VAULT router mount, `frontend-vite/` returning-patient keystore port, `LAB-002` booking slots, and production KMS/S3/AV/backup sign-off. [Final Audit](AAROGEN_WEB_002_FINAL_AUDIT.md) · [Production Readiness](AAROGEN_WEB_002_PRODUCTION_READINESS.md).

## WEB-002-HARDENING milestone update · 9 December 2026

Ported compatible PBKDF2-HMAC-SHA256 + AES-256-GCM X25519 browser keystore (`keystore.ts`), key rotation, encrypted `.json` backup/restore, and strict scannable Digital Health Card QR rendering (`healthCardQr.ts` + `qrcode`) into `frontend-vite/`. `frontend-vite` (`39/39` Vitest, `typecheck`, `lint`, `build`), Next.js `frontend/` (`tsc --noEmit`, `lint`), and PostgreSQL 18.4 `run_parity.py --vault002` (`98/98` passed) all succeeded. Production cutover remains blocked on PHR/VAULT router mount, `LAB-002` booking slots, and production KMS/S3/AV/backup sign-off. [Hardening Audit](AAROGEN_WEB_002_HARDENING_AUDIT.md) · [Hardening Test Report](AAROGEN_WEB_002_HARDENING_TEST_REPORT.md).

## WEB-003 milestone update · 9 December 2026

Completed Doctor Portal (`frontend-vite/src/pages/doctor/`) covering Dashboard, Patient Search, Access & Consent, Patient Records Workspace, Consultations, Clinical Notes & Diagnosis, E-Prescriptions, Lab Orders, Authorized Reports (`DoctorEncryptedReportModal`), and Profile/X25519 PoP Key Management (`DoctorSettingsPage`). `frontend-vite` (`44/44` Vitest, `typecheck`, `lint`, `build`), Next.js `frontend/` (`tsc --noEmit`, `lint`), and PostgreSQL 18.4 `run_parity.py --vault002` (`98/98` passed) all succeeded. [WEB-003 Audit](AAROGEN_WEB_003_AUDIT.md) · [WEB-003 Test Report](AAROGEN_WEB_003_TEST_REPORT.md).

## WEB-003-VERIFY milestone update · 9 December 2026

Independent Doctor Portal verification completed (`VERIFIED FOR SANDBOX TESTING`). `frontend-vite` (`48/48` Vitest including 4 negative security suites), Next.js `frontend/` (`tsc --noEmit`, `lint`), Playwright (`30/30` Doctor Portal viewport checks across `375x812`, `768x1024`, `1280x800`), and PostgreSQL 18.4 `run_parity.py --vault002` (`98/98` passed) all succeeded. Identified `GET /patients/lookup` vs `POST /patients/lookup` (`is_lab_staff`-only) contract mismatch and documented backend-blocked items. [Verify Audit](AAROGEN_WEB_003_VERIFY_AUDIT.md) · [Verify Test Report](AAROGEN_WEB_003_VERIFY_TEST_REPORT.md).

## WEB-003-FIX milestone update · 9 December 2026

Removed `GET /patients/lookup` mismatch from `DoctorPatientsPage.tsx` and aligned Doctor patient access to `POST /api/v1/doctors/consent-requests` (`duration_hours` `1–720`). `frontend-vite` (`51/51` Vitest, `typecheck`, `lint`, `build`), Next.js `frontend/` (`tsc --noEmit`, `lint`), and PostgreSQL 18.4 `run_parity.py --vault002` (`98/98` passed) all succeeded. [Fix Audit](AAROGEN_WEB_003_FIX_AUDIT.md) · [Fix Test Report](AAROGEN_WEB_003_FIX_TEST_REPORT.md).

## WEB-004 milestone update · 9 December 2026

Implemented 5 role-specific Laboratory Portal experiences (`LAB_ADMIN`, `BRANCH_ADMIN`, `RECEPTIONIST`, `TECHNICIAN`, `PATHOLOGIST`) in `frontend-vite/src/pages/lab/` with small-cell privacy suppression (`<5`), unpaid-only invoice voiding, Ed25519 signing custody, and RBAC route guards. `frontend-vite` (`57/57` Vitest), Next.js `frontend/` (`tsc --noEmit`, `lint`), Playwright (`15/15` role-viewport checks), and PostgreSQL 18.4 `run_parity.py --vault002` (`98/98` passed) all succeeded. [WEB-004 Audit](AAROGEN_WEB_004_AUDIT.md) · [WEB-004 Test Report](AAROGEN_WEB_004_TEST_REPORT.md).

## WEB-004-VERIFY milestone update · 9 December 2026

Independent Laboratory Portal verification completed (`VERIFIED WITH LIMITATIONS`). Identified and fixed 6 frontend/backend contract mismatches (`results/review`, `results/verify`, `qc/runs`, `orders/{id}/recipient`, `orders/{id}/verified-pdf`, `billing/payments`, and `billing` invoice fields). `frontend-vite` (`60/60` Vitest), Next.js `frontend/` (`tsc --noEmit`, `lint`), Playwright (`15/15` role-viewport checks), and `run_parity.py --vault002` (`98/98` passed) succeeded; `run_parity.py --branch-review` failed on `alembic upgrade head` (`KeyError: '0010_doctor_keys_and_reencrypted_capsules'`). [Verify Audit](AAROGEN_WEB_004_VERIFY_AUDIT.md) · [Verify Test Report](AAROGEN_WEB_004_VERIFY_TEST_REPORT.md).

## BACKEND-001 milestone update · 9 December 2026

Repaired Alembic migration lineage (`VERIFIED`) by chaining `0011_sync_model_columns.py` `down_revision` from the non-existent filename stem `0010_doctor_keys_and_reencrypted_capsules` onto `0019_numeric_health_ids`. Verified single linear head (`0011_sync_model_columns`) across all 20 revisions, `run_parity.py --branch-review` (`6/6` pytest, `16` forced RLS tables, `17` policies), `run_parity.py --vault002` (`98/98` pytest), and disposable PostgreSQL 18.4 upgrade/downgrade/backup-restore/restricted-role RLS tests. [Migration Audit](AAROGEN_BACKEND_001_MIGRATION_AUDIT.md) · [Database Tests](AAROGEN_BACKEND_001_DATABASE_TESTS.md).

## BRANCH-003 milestone update · 9 December 2026

Implemented `BRANCH-003` Laboratory Branch Management sandbox backend (`VERIFIED WITH LIMITATIONS`) in `backend/app/branch_sandbox/` (`app.py`, `integration.py`, `auth004.sql`) and Alembic migration `0020_branch_sandbox_schema.py` (`down_revision = "0011_sync_model_columns"`). Added branch listing/assigned/update/verify-site/deactivate/audit-history, pathologist assignment revocation, branch handoff listing, and D6 legacy attribution resolution; integrated `<BranchDirectoryCard />` and typed `branchSandbox` endpoints into `frontend-vite/`. Verified with `run_parity.py --branch-review` (`6/6`), `run_parity.py --vault002` (`98/98`), disposable PostgreSQL `BRANCH-002` + `BRANCH-003` pytest (`6/6`), `frontend-vite` (`62/62` Vitest, `typecheck`, `lint`, `build`), and Next.js `frontend/` (`tsc --noEmit`, `lint`). Production routers remain unmounted per D8. [Audit](AAROGEN_BRANCH_003_AUDIT.md) · [Test Report](AAROGEN_BRANCH_003_TEST_REPORT.md).

## AUTH004-REGRESSION-001 milestone update · 9 December 2026

Resolved `auth004_clinical_diagnostic.py::test_critical_alert_acknowledgement_preserves_structured_reference` (`VERIFIED`). Root cause: `backend/app/core/logging.py` phone regex lacked a leading boundary (`(?<![A-Za-z0-9])`), corrupting `ab6789123456` inside UUIDs to `ab[REDACTED_PHONE]` when `record_audit_event()` (`backend/app/services/audit.py`) sanitized `AuditEvent.details["alert"]`. Fixed `logging.py` regex, preserved canonical UUIDs in `audit.py`, and added `test_critical_alert_security.py`. Verified post-fix with `run_parity.py --auth004` (`162 passed, 31 skipped` Python, `1/1` `auth004_clinical_diagnostic.py`, `32/32` NestJS parity), `run_parity.py --branch-review` (`6/6`), and `run_parity.py --vault002` (`98/98`). [Audit](AAROGEN_AUTH004_REGRESSION_001_AUDIT.md) · [Test Report](AAROGEN_AUTH004_REGRESSION_001_TEST_REPORT.md).


## ANDROID-004 | Native Doctor workspace | 12 December 2026

**VERIFIED WITH LIMITATIONS** in the disposable environment. Doctor permissions and MFA, patient-controlled consent, signed report decryption, clinical records, lab orders, encrypted keys and Patient App regressions were exercised. The installed debug APK 0.4.0+5 passed the separate login through logout test. Cold starts were slow. Physical-device acceptance was not executed and production remains blocked.

See the [implementation record](AAROGEN_ANDROID_004_CLOSURE.md), [test evidence](AAROGEN_ANDROID_004_TEST_REPORT.md) and [verified APK record](AAROGEN_ANDROID_004_APK_BUILD.md).


## ANDROID-005 | 12 December 2026

Native laboratory workspaces in apps/android/lib/features/lab, branch and staff checks in backend/app/booking, patient and doctor clinical integration, scoped Vite MFA, real AVD integration and packaged acceptance completed within sandbox limits. No new migration. Standalone debug 0.6.0+7 on com.aarogen.health matched the installed digest. The previous CLINICAL-004 binary was preserved with its launch configuration limitation.

[Implementation and A through Z verification](AAROGEN_ANDROID_005_CLOSURE.md) | [API matrix](AAROGEN_ANDROID_005_API_MATRIX.md) | [Test evidence](AAROGEN_ANDROID_005_TEST_REPORT.md)


## 12 December 2026 | CLINICAL-005 | VERIFIED WITH LIMITATIONS

The isolated FastAPI booking service now supports reasoned correction, immutable drafts and issued versions, independent clinical review, QC revalidation, workstation Ed25519 signing, patient and consent-bound Doctor access, withdrawal and a wrong-identity hold. In-app notices are filtered on every refresh. A real Chromium and Android emulator journey exercised both encrypted PDF versions. The separately verified com.aarogen.health 0.7.0+8 debug package passed the installed staff check. See [A-Z closure](AAROGEN_CLINICAL_005_CLOSURE.md), [test report](AAROGEN_CLINICAL_005_TEST_REPORT.md) and [remaining work](AAROGEN_CLINICAL_005_REMAINING_WORK.md). Physical device NOT EXECUTED. Production BLOCKED. No real data, production activation or external delivery.


## ANDROID-006 | 13 December 2026 | VERIFIED WITH LIMITATIONS in the isolated development environment. com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. 71 Flutter, 8 notification and 3 CLINICAL-005 tests passed. The native Patient V1/V2 integration and installed staff smoke passed. External delivery and production BLOCKED. Physical acceptance NOT EXECUTED. See AAROGEN_ANDROID_006_CLOSURE.md.
