# AAROGEN — Project Current Status

## PERFORMANCE-001 · 23 December 2026

**PARTIAL · TEST ONLY. Production and external distribution BLOCKED.** The paired 60-report history retained identical JSON and reduced SQL statements from 209 to 31, with median latency 156.367 to 48.464 ms. Vite transferred 34.3% less initial JavaScript. Ten simulated readers passed the short stage. The 25-user p95 was 350.864 ms. The final refreshed session completed 2,700 reads over 1,071.542 s with a pacing gap, after separate CPU and token-expiry stops. No clinical policy, release gate, database schema or native package changed. See [closure](AAROGEN_PERFORMANCE_001_CLOSURE.md), [test ledger](AAROGEN_PERFORMANCE_001_TEST_REPORT.md) and [remaining work](AAROGEN_PERFORMANCE_001_REMAINING_WORK.md).

## QA-FINAL-001 · 22 December 2026

**PARTIAL · TEST ONLY. Production and external distribution BLOCKED.** The baseline retained 13 verified RELEASE-001 packages and the original 1,722-entry archive. Reconciliation found 214 screens and panels, 16 verified with limitations, 185 partial and 13 without a mapped runtime action. Of 17 defects, four P1 and thirteen P2 have scoped corrections. No confirmed P0 in the tested cases. Keep QF14 under independent clinical review. QA covered 352 distinct API method and path combinations, isolated PostgreSQL, Chromium, the Android emulator, installed Windows, and simulated hardware. A paid appointment cannot follow the pre-check-in cancellation path. Real Redis, full protected UI coverage, physical devices, clinical approval and external provider checks remain outstanding.

See [QA closure](AAROGEN_QA_FINAL_001_CLOSURE.md), [run ledger](AAROGEN_QA_FINAL_001_TEST_REPORT.md), [screen matrix](AAROGEN_QA_FINAL_001_ACCEPTANCE_MATRIX.csv) and [remaining work](AAROGEN_QA_FINAL_001_REMAINING_WORK.md). The release history follows below.

## RELEASE-001 · 21 December 2026

**PARTIAL · TEST ONLY · staging and production BLOCKED**. This section supersedes earlier current-status statements for active work. Historical reports remain scoped to the versions, devices and environments they identify.

| Area | Current baseline and evidence | Open acceptance |
|---|---|---|
| Backend | FastAPI 0.1.0 is authoritative. PostgreSQL 18.4, single Alembic head 0037_clinical_acceptance. Read-only NestJS 0.1.0 parity. Disposable migration rollback, recovery, authentication, RLS and synthetic financial checks. | Redis process test skipped. Verify private infrastructure, monitored workload, backup and disaster recovery with independent owners. |
| Android | com.aarogen.health 0.10.6+18. Debug, profile, release-mode test APKs and AAB checked. Release guard and configured welcome exercised on API 30. | Physical devices, splash and layout sign-off, accessibility, biometric and real push, performance variance and authorized signing. |
| Windows | AAROGEN Desktop Test 0.4.8 x64. Two EXEs, two NSIS installers and one MSI. Debug synthetic workspace tests and release offline restart passed. | MSI installation lifecycle, clinical workstation, certificate and managed distribution. |
| Web | Next and React/Vite 0.1.0. Production builds, audits of revised locks, packaged HTML checks and synthetic Chromium smoke passed. | Cross-browser UI, route and CSP review, chunk size and load work. |
| Lab and privacy | Booking, QC policies, report verification and amendments, clinical history, safety holds, consent, encrypted documents, privacy workflow and gateway 0.3.0 simulator. | Approved clinical decisions, laboratory SOPs, QC values, legal review, supervised physical equipment and site testing. |
| Delivery | Synthetic payment, mail, notification and provider paths only. Local manifest and source export with external SHA-256. | Independent security and supply-chain assessment, production provider and payment acceptance, key management, controlled pilot and release authority. |

The combined synthetic rerun passed Android registration and recovery, Windows check-in and invoicing, payment recovery, browser and gateway handoff, QC escalation, signed report revision, consent and restored-data checks. The first run encountered a network error during Android doctor review. Investigate this intermittency before any pilot. The separate unavailable-backend test kept the workspace locked.

See [closure](AAROGEN_RELEASE_001_CLOSURE.md), [test report](AAROGEN_RELEASE_001_TEST_REPORT.md), [13-package inventory](AAROGEN_RELEASE_001_ARTIFACT_MANIFEST.json) and [open work](AAROGEN_RELEASE_001_REMAINING_WORK.md). The clean source file is `D:\AarogenDev\hp-local\AAROGEN-RELEASE-001-source.zip`. Artifacts live in `D:\AarogenDev\hp-local\release-001\packages`. Recommended next milestone is RELEASE-002, independent verification and controlled staging preparation. No deployment is authorized.

# Archived status reports · December 2026

The following sections describe earlier checkpoints and preserve their original conclusions.

## Synchronized Milestone Verdict

| Milestone / Track | Reconciled Status | Evidence Basis |
| --- | --- | --- |
| **ANDROID-003-FIX** (`com.aarogen.health`, `0.3.1+4`) | **VERIFIED WITH LIMITATIONS** (Software & Emulator); **NOT EXECUTED** (Physical Device) | Full closure suite passed on **API 30** emulator (`run_parity.py --android003-fix`), **API 37** verified LAB-002 booking-to-signed-PDF + universal APK install/launch (`cce656cc...`), `29` local Flutter tests + `63/63` Vite + `98/98` VAULT-002 + `168` AUTH-004 + `8/8` LAB-002 + `6/6` branch-review. Physical-device testing and live SMS/SMTP/KMS/S3/AV remain open. |
| **LAB-002 / LAB-002-FINAL & Configurable QC Policy** | **VERIFIED WITH LIMITATIONS** (Sandbox Only) | Migrations `0021`–`0023` (`booking_sandbox`), branch-bound QC policy lifecycle (`DRAFT`→`ACTIVE`→`SUPERSEDED`/`REVOKED`), `run_parity.py --lab002` (`8/8`), `QualityPolicies.tsx` (`63/63` Vite). Production activation blocked pending lab-approved SOPs. |
| **BRANCH-003 & AUTH004-REGRESSION-001** | **VERIFIED WITH LIMITATIONS** (Sandbox Only) | `0020_branch_sandbox_schema`, `6/6` `--branch-review`, `162 passed, 31 skipped` `--auth004` + `32/32` Nest parity + `CRITICAL_ALERT_ACK` UUID preservation. |
| **WEB-002 / WEB-003 / WEB-004 (`frontend-vite/`)** | **VERIFIED FOR SANDBOX TESTING** | `63/63` Vitest (`15/15` files), `tsc --noEmit`, `eslint .`, `vite build` (`1723` modules). |
| **ANDROID-004 (Native Doctor App)** | **READY TO START** | Doctor APIs, consent, PoP X25519 key enrollment, and report capsule contracts audited in `AAROGEN_ANDROID_004_READINESS.md`. |
| **Production Cutover** | **BLOCKED** | Sandbox routers unmounted (`router.py`), `docker-compose.yml` targets PostgreSQL 16 vs PostgreSQL 18.4 acceptance evidence, live SMS/SMTP/KMS/S3/AV & physical-device sign-off pending. |

## Production Integration Gaps (Audited Without Activating Production)

1. **Main FastAPI Router (`backend/app/api/v1/router.py`):** Only production clinical/auth/lab/patient/doctor/consent/qc/billing routers are mounted. `booking_sandbox` (`/lab-booking`), `branch_sandbox` (`/sandbox/laboratories`), and `phr_sandbox` (`/phr`) remain isolated and unmounted.
2. **PostgreSQL Version Skew (`infrastructure/docker/docker-compose.yml` vs Test Runner):** `docker-compose.yml` pins `postgres:16-alpine`, whereas all `run_parity.py` (`--auth004`, `--vault002`, `--branch-review`, `--lab002`) acceptance evidence was executed on **PostgreSQL 18.4**. Production Compose/rehearsal must align and verify against the target PostgreSQL major version.
3. **Web Frontend Production Selection:** Both `frontend/` (Next.js) and `frontend-vite/` (React + TypeScript + Vite) coexist; production cutover must designate the primary portal build and retire or proxy legacy routes cleanly.
4. **Notification Delivery & Branding:** `SMS_PROVIDER=mock` in tests; live Twilio/SMTP delivery receipts, notification outbox/retry status, and final production branding/legal origins remain unverified in live environments.
5. **Android Environment Config (`apps/android/lib/app/configuration.dart`):** Enforces `AAROGEN_ENV` (`emulator`, `local`, `sandbox`, `staging`, `production`), rejects `development && !debug`, and restricts HTTP to loopback. Production builds require signed release keystore (not Android Debug `CN=Android Debug`) and HTTPS `AAROGEN_API_BASE_URL` / `AAROGEN_LEGAL_ORIGIN`.


## 12 December 2026 | CLINICAL-005 | VERIFIED WITH LIMITATIONS

The isolated FastAPI booking service now supports reasoned correction, immutable drafts and issued versions, independent clinical review, QC revalidation, workstation Ed25519 signing, patient and consent-bound Doctor access, withdrawal and a wrong-identity hold. In-app notices are filtered on every refresh. A real Chromium and Android emulator journey exercised both encrypted PDF versions. The separately verified com.aarogen.health 0.7.0+8 debug package passed the installed staff check. See [A-Z closure](AAROGEN_CLINICAL_005_CLOSURE.md), [test report](AAROGEN_CLINICAL_005_TEST_REPORT.md) and [remaining work](AAROGEN_CLINICAL_005_REMAINING_WORK.md). Physical device NOT EXECUTED. Production BLOCKED. No real data, production activation or external delivery.


## ANDROID-006 | 13 December 2026 | VERIFIED WITH LIMITATIONS in the isolated development environment. com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. 71 Flutter, 8 notification and 3 CLINICAL-005 tests passed. The native Patient V1/V2 integration and installed staff smoke passed. External delivery and production BLOCKED. Physical acceptance NOT EXECUTED. See AAROGEN_ANDROID_006_CLOSURE.md.
