# Development checkpoint · PERFORMANCE-002

## PERFORMANCE-002 · 23 December 2026

**IN PROGRESS · TEST ONLY. Production BLOCKED.** Verified all 1,776 archived PERFORMANCE-001 inputs before edits, prior CRCs and SHA-256, old workload and interval 7. Added opt-in diagnostics under backend/tests/performance002.py. Track progress under D:/AarogenDev/hp-local/performance-002/logs and results. A completed run has a .exit marker. Check each stage stop and the request counts before advancing. Preserve failed runs.

Current progress at 10:52 IST. Base, pooled and joined short tests finished. The joined test passed 25 readers once at p95 224.474 ms with a test-only 20+10 pool. Gateway batches 100, 500 and 1,000 passed. Payment duplicate reporting failed in mixed, so the signed event is now claimed transactionally. The mixed2 repeat passed with a balanced ledger, concurrent refund, booking and denial assertions. The failure profile verified pool recovery. Tier 2 stopped for RAM before seeding. Continue with isolated paired history, qualified Tier 2 retry, web and native regressions, a guarded progressive replica and the 30-minute smoke if resources allow. Capture results and export only reviewed evidence.

Update at 11:16 IST. Local HTTPS browser, integration, auth, LAB-002, clinical correction, gateway, vault, static Compose and staging preflight completed with exit zero. Two live Redis tests skipped. Retain the earlier failed duplicate callback and low RAM evidence. Web, Rust, Flutter, contracts and installed Windows verification precede matched, tier2 if sufficient reserve, confirm and sustained. After sustained run worker, mixed3 and branch. See scripts/performance002_report.py and scripts/performance002_export.py for packaging. Keep production disabled.

## PERFORMANCE-001 · 23 December 2026

Prior milestone PARTIAL. See [handover](AAROGEN_PERFORMANCE_001_CLOSURE.md). All previous source, evidence and package archives stay separate.

## QA-FINAL-001 · 22 December 2026

**PARTIAL · TEST ONLY. Production and external distribution BLOCKED.** The baseline retained 13 verified RELEASE-001 packages and the original 1,722-entry archive. Reconciliation found 214 screens and panels, 16 verified with limitations, 185 partial and 13 without a mapped runtime action. Of 17 defects, four P1 and thirteen P2 have scoped corrections. No confirmed P0 in the tested cases. Keep QF14 under independent clinical review. QA covered 352 distinct API method and path combinations, isolated PostgreSQL, Chromium, the Android emulator, installed Windows, and simulated hardware. A paid appointment cannot follow the pre-check-in cancellation path. Real Redis, full protected UI coverage, physical devices, clinical approval and external provider checks remain outstanding.

Use D:/AarogenDev/hp-local/qa-final-001/SHA256SUMS.txt to verify the detached source, evidence and TEST ONLY packages. Retain the RELEASE-001 artifacts, local keys, databases, both Next caches and all unrelated workspace changes. The proposed QA-FINAL-002 starts from the screen matrix and outstanding gates in AAROGEN_QA_FINAL_001_REMAINING_WORK.md. Do not enable real providers, clinical use or deployment.

## RELEASE-001 · 21 December 2026

**PARTIAL · TEST ONLY. Staging and production BLOCKED.** Android 0.10.6+18, desktop 0.4.8, web 0.1.0, FastAPI 0.1.0, Nest 0.1.0 and gateway 0.3.0. PostgreSQL 18.4 and Alembic 0037_clinical_acceptance.

The combined synthetic rerun passed Android registration and recovery, Windows check-in and invoicing, payment recovery, browser and gateway handoff, QC escalation, signed report revision, consent and restored-data checks. The first run encountered a network error during Android doctor review. Investigate this intermittency before any pilot. The separate unavailable-backend test kept the workspace locked.

Package inventory and checksums are in D:\AarogenDev\hp-local\release-001. Separate source ZIP and .sha256 sidecar in the parent. Review [closure](AAROGEN_RELEASE_001_CLOSURE.md), [current status](AAROGEN_PROJECT_CURRENT_STATUS.md) and [remaining work](AAROGEN_RELEASE_001_REMAINING_WORK.md). Resume with RELEASE-002 for independent verification and controlled staging preparation. Retain earlier artifacts, local storage junctions and historical records.

## Earlier checkpoints

## CLINICAL-ACCEPTANCE-001 · 21 December 2026

- **Status:** `VERIFIED WITH LIMITATIONS` (**TEST ONLY · Production BLOCKED**)
- **Alembic head:** `0037_clinical_acceptance` (single head; upgrade, downgrade through `0028_android_006`, and re-upgrade verified on disposable PostgreSQL 18.4)
- **Native Versions Preserved:** Android `0.10.5+17`, Windows `0.4.7` (no native source changes in `CLINICAL-ACCEPTANCE-001`; artifacts preserved at `D:\AarogenDev\hp-local\artifacts\`)
- **Governance & Clinical Safety Changes:**
  - `backend/alembic/versions/0037_clinical_acceptance.py`: expanded `admin_privacy_requests` request types non-destructively (`DUPLICATE_IDENTITY`, `DELETION`, `GRIEVANCE`), added doctor qualification/evidence/review-due columns (`qualification_ref`, `evidence_ref`, `review_due`), and added RLS-protected `booking_sandbox.observation_history`, 3-stage `booking_sandbox.safety_review` (`OPEN` -> `ACKNOWLEDGED` -> `REVIEWED`), cross-branch `pending_safety(lab, order)` release block, and `review_totals()`.
  - `backend/app/booking/safety.py`, `backend/app/booking/{bench,quality,release}.py`, `backend/app/api/deps.py`, `backend/app/api/doctor_access.py`, `backend/app/api/v1/{admin,clinical_004,diagnostics,doctors}.py`, `frontend-vite/src/pages/admin/AdminPortal.tsx`: enforced `review_due` expiry at authentication, locked privacy request decisions against stale/terminal re-decisions, sealed observation edits under tenant DEK, enforced cancelled order/prescription blocks across bench/PDF/QR verification, and surfaced governance counts in Admin UI.
  - `scripts/clinical_inventory.py` -> `documentation/AAROGEN_CLINICAL_OPERATIONS.csv`: AST route inventory (`371 route declarations`).
- **Regressions Observed (all exit `0`):** `--lab002` (`10 passed` w/ `clinical_acceptance001`, Chromium & `integration_restore.clinical_links`), `--vault002` (`98 passed`), `--auth004` (`215 passed, 46 skipped` Python, `1 passed` clinical diag, `32 passed` NestJS parity), `--backend-integration` (`68 passed, 1 skipped` [`redis-server`]), `run_staging001_acceptance.py` (`PASS`), `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS`), `test_security_004.py` + `test_security_001_hardening.py` (`8 passed`), `CLINICAL004` (`1 passed`), `CLINICAL005` (`3 passed`), `GATEWAY002` (`9 passed`), `ANDROID006` (`11 passed`), `frontend` (`tsc` + `lint` PASS), `frontend-vite` (`tsc`, `lint` 0 errors, `69 passed`, `build`), `apps/desktop` (`5` Vitest, `build`, `10` Rust, `clippy`), `lab-gateway` (`14 passed`), `apps/android` (`flutter analyze` `0` issues, `85 passed, 2 skipped`), `ruff --select S` (`0` errors), `staging_preflight.py --allow-testing` (`PREFLIGHT_OK`), `test_export_clean_source.py` (`3 passed`).
- **External Blockers Retained:** Dependent/guardian mode NOT IMPLEMENTED (blocked), live external verification/ABDM/payment/ClamAV/S3/KMS providers, local `redis-server`/Docker Engine, physical hardware/devices, independent third-party security approval, legal/regulatory review, and qualified clinical/organizational sign-off remain **BLOCKED / NOT EXECUTED**.
- **Next Milestone:** `RELEASE-001` — application packaging, release integrity, production signing readiness and distribution preparation, subject to verified mandatory release gates.
- **CLINICAL-ACCEPTANCE-001 Documents:**
  - [AAROGEN_CLINICAL_ACCEPTANCE_001_CLOSURE.md](./AAROGEN_CLINICAL_ACCEPTANCE_001_CLOSURE.md)
  - [AAROGEN_CLINICAL_ACCEPTANCE_001_TEST_REPORT.md](./AAROGEN_CLINICAL_ACCEPTANCE_001_TEST_REPORT.md)
  - [AAROGEN_CLINICAL_SAFETY_REGISTER.md](./AAROGEN_CLINICAL_SAFETY_REGISTER.md)
  - [AAROGEN_CLINICAL_SOP_REQUIREMENTS.md](./AAROGEN_CLINICAL_SOP_REQUIREMENTS.md)
  - [AAROGEN_PRIVACY_AND_REGULATORY_REGISTER.md](./AAROGEN_PRIVACY_AND_REGULATORY_REGISTER.md)
  - [AAROGEN_PROFESSIONAL_APPROVAL_REGISTER.md](./AAROGEN_PROFESSIONAL_APPROVAL_REGISTER.md)
  - [AAROGEN_CLINICAL_ACCEPTANCE_001_DEFECT_REGISTER.md](./AAROGEN_CLINICAL_ACCEPTANCE_001_DEFECT_REGISTER.md)
  - [AAROGEN_CLINICAL_OPERATIONS.csv](./AAROGEN_CLINICAL_OPERATIONS.csv)

## HARDWARE-001 · 21 December 2026

**VERIFIED WITH LIMITATIONS** for synthetic software. Of 30 decisions, 11 are VERIFIED, 14 VERIFIED WITH LIMITATIONS and 5 BLOCKED. The connected Android emulator, installed Windows 0.4.7, gateway and Chromium test passed including correction and restore. Following the last rejected-sample display guard, the gateway suite passed 8/8 and the Windows and Chromium LAB-002 repeat passed 10/10. Backend integration passed 68 tests with one local redis-server skip. A rejected sample's prior staged reservation remains protected and cannot be transferred automatically.

**TEST ONLY · Production BLOCKED.** No clinical configuration, provider activation, physical device operation or procurement. The [closure and 30 verdicts](AAROGEN_HARDWARE_001_CLOSURE.md), [test report](AAROGEN_HARDWARE_001_TEST_REPORT.md), [device register](AAROGEN_HARDWARE_001_COMPATIBILITY_REGISTER.md), [defects](AAROGEN_HARDWARE_001_DEFECT_REGISTER.md) and [professional approvals](AAROGEN_HARDWARE_001_PROFESSIONAL_APPROVAL_REGISTER.md) supersede older status entries for this milestone.

- Database migrations advance 0034 through `0035_hardware_001` to `0036_notice_dispatch` on disposable instances only. Do not grant the notification worker direct user table access. Provision the lease checker through the restricted integration grants.
- Current TEST ONLY Windows build is 0.4.7. Installed under `D:\AarogenDev\hp-local\na01-test-install`. Previous 0.4.6 installed files retained under `artifacts\0.4.6\installed`. Android stays at 0.10.5+17. Its temporary pinned integration driver is excluded from distribution.
- The gateway supports four bounded TEST ONLY profiles, encrypted recovery, ordered association and technician staging. Desktop supports simulated card and barcode input and in-memory virtual printing. Signing remains limited to an approved browser workstation.
- New artifacts use `D:\AarogenDev\hp-local\artifacts\AAROGEN-HARDWARE-001-*`. The clean source archive and its separate SHA-256 sidecar are under `D:\AarogenDev\hp-local`. Preserve all eight junctions, Webpack caches, prior build artifacts, database data, keys and backups.
- Next milestone is **CLINICAL-ACCEPTANCE-001** for governance, operational SOP readiness, privacy review and qualified professional approval. Any physical or clinical approval remains outstanding.

## Previous checkpoint · SECURITY-004

## SECURITY-004 · 20 December 2026

- **Status:** `VERIFIED WITH LIMITATIONS`
- **Alembic head:** `0034_core_integrity_0034` (single head, verified against disposable PostgreSQL 18.4)
- **Native Versions Preserved:** Android `0.10.5+17`, Windows `0.4.6` (no native source edits)
- **Security Remediations:**
  - `backend/app/core/security.py`: `decode_access_token` aligned with `backend-nest/src/auth/credentials.ts` to reject unexpected `iss` or `aud` claims.
  - `backend/app/core/config.py`: `validate_production_guards()` enforces `DEBUG == False` in `production` and `staging`.
  - `backend/app/main.py`: added `/auth/mfa/{verify,confirm,recovery}` to `sanitize_session_input_error` (`Cache-Control: no-store`) and omitted `documentation` from `GET /` in `production`.
  - `backend/tests/test_security_004.py`: added defensive regression coverage (`8 passed` combined with `test_security_001_hardening.py`).
- **Verification Executed (all exit `0`):**
  - `pytest -p no:cacheprovider backend\tests\test_security_004.py backend\tests\test_security_001_hardening.py -q` -> `8 passed`
  - `python -u backend-nest\test\run_parity.py --auth004` -> `215 passed, 46 skipped` (Python), `1 passed` (clinical diag), `32 passed` (NestJS parity)
  - `python -u backend-nest\test\run_parity.py --backend-integration` -> `68 passed, 1 skipped` (`redis-server`)
  - `python backend\tests\run_staging001_acceptance.py` -> `STAGING_001_WORKFLOW_PASS`, `SECURITY_PASS`, `BENCH n=30 errs=0 p50=3.28ms p95=3.66ms`, `RECOVERY_PASS`, `BACKUP_RESTORE_PASS backup_s=0.39 restore_s=2.16 ledger=4 unbalanced=0`
  - `scripts/staging_preflight.py --allow-testing` -> `PREFLIGHT_OK: single_alembic_head=0034_core_integrity_0034 environment=testing yaml_strict=PASS`
  - `ruff check --no-cache --select S backend\app lab-gateway\aarogen_gateway` -> `All checks passed!`
  - `npm --prefix {backend-nest,frontend-vite,frontend,apps\desktop} audit --omit=dev` -> `found 0 vulnerabilities`
  - `frontend-vite`: `69 passed`; `apps/desktop`: `5` Vitest, `10` Rust, `cargo clippy --offline -- -D warnings` (`0` warnings); `lab-gateway`: `6 passed`; `apps/android`: `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (`85 passed, 2 skipped`); `test_export_clean_source.py` (`3 passed`); `8` CycloneDX `1.5` SBOMs verified; tracked-file secret scan `0` hits.
- **Blockers / Limitations:** Docker Engine, `redis-server`, local external scanners (`bandit`, `semgrep`, `pip-audit`, `cargo-audit`, `gitleaks`, `trivy`), live external providers, physical devices/hardware, independent third-party penetration testing, and legal/clinical approvals remain **BLOCKED / NOT EXECUTED**. Production remains **BLOCKED**.
- **Next Milestone:** `HARDWARE-001` — authorized hardware compatibility and laboratory workflow acceptance by qualified personnel.
- **SECURITY-004 Documents:**
  - [AAROGEN_SECURITY_004_CLOSURE.md](./AAROGEN_SECURITY_004_CLOSURE.md)
  - [AAROGEN_SECURITY_004_VULNERABILITY_REGISTER.md](./AAROGEN_SECURITY_004_VULNERABILITY_REGISTER.md)
  - [AAROGEN_SECURITY_004_TEST_REPORT.md](./AAROGEN_SECURITY_004_TEST_REPORT.md)
  - [AAROGEN_SECURITY_004_THREAT_MODEL.md](./AAROGEN_SECURITY_004_THREAT_MODEL.md)
  - [AAROGEN_SECURITY_004_INCIDENT_RESPONSE.md](./AAROGEN_SECURITY_004_INCIDENT_RESPONSE.md)
  - [AAROGEN_SECURITY_004_INDEPENDENT_REVIEW_REGISTER.md](./AAROGEN_SECURITY_004_INDEPENDENT_REVIEW_REGISTER.md)

## STAGING-001 · 20 December 2026

- **Status:** `VERIFIED WITH LIMITATIONS`
- **Alembic head:** `0034_core_integrity_0034` (single head, verified against disposable PostgreSQL 18.4)
- **Native Versions Preserved:** Android `0.10.5+17`, Windows `0.4.6`
- **Infrastructure & Automation Hardening:**
  - `infrastructure/docker/docker-compose.staging.yml`: `x-logging` (`json-file`, `max-size: "10m"`, `max-file: "5"`), `restart: unless-stopped`, `deploy.resources.limits` (`postgres` 1536M / 1.5 CPUs, `redis` 256M / 0.5 CPUs), `monitoring` profile (`prometheus:v3.2.1` on `127.0.0.1:19090`, `grafana:11.5.2` on `127.0.0.1:13000`, `GF_SECURITY_ADMIN_PASSWORD` required).
  - `.github/workflows/staging-deploy.yml`: `workflow_dispatch` with `contents: read`, `preflight-and-verify` job, and `environment: staging` approval gate.
  - `scripts/staging_preflight.py`: strict YAML validation extended to `infrastructure/monitoring/prometheus.yml`, `infrastructure/monitoring/alerts.yml`, and `.github/workflows/staging-deploy.yml`.
- **Verification Executed:**
  - `scripts/staging_preflight.py --allow-testing` -> `PREFLIGHT_OK: single_alembic_head=0034_core_integrity_0034 environment=testing yaml_strict=PASS`
  - `backend/tests/run_staging001_acceptance.py` (disposable PostgreSQL 18.4 + live Uvicorn) -> `STAGING_001_WORKFLOW_PASS`, `STAGING_001_SECURITY_PASS`, `STAGING_001_BENCH n=30 errs=0 p50_ms=4.73 p95_ms=12.89`, `STAGING_001_RECOVERY_PASS`, `STAGING_001_BACKUP_RESTORE_PASS backup_s=0.38 restore_s=1.93 ledger=4 unbalanced=0`
  - `ruff check --no-cache --select S backend\app lab-gateway\aarogen_gateway` -> `All checks passed!`
  - `npm --prefix frontend-vite audit --omit=dev`, `npm --prefix frontend audit --omit=dev`, `npm --prefix apps\desktop audit --omit=dev` -> `found 0 vulnerabilities`
  - `python scripts/test_export_clean_source.py` -> `Ran 3 tests ... OK`
- **Blockers / Limitations:** Docker Engine, Redis server, and external scanners (`bandit`, `semgrep`, `pip-audit`, `cargo-audit`, `gitleaks`, `trivy`) are not installed locally; remote cloud staging deployment remains unexecuted (`BLOCKED` pending approval); production remains `BLOCKED`.
- **Next Milestone:** `SECURITY-004` (subject to staging readiness and actual acceptance evidence).
- **STAGING-001 Documents:**
  - [AAROGEN_STAGING_001_CLOSURE.md](./AAROGEN_STAGING_001_CLOSURE.md)
  - [AAROGEN_STAGING_001_TEST_REPORT.md](./AAROGEN_STAGING_001_TEST_REPORT.md)
  - [AAROGEN_STAGING_001_DEPLOYMENT_RUNBOOK.md](./AAROGEN_STAGING_001_DEPLOYMENT_RUNBOOK.md)
  - [AAROGEN_STAGING_001_APPROVAL_REGISTER.md](./AAROGEN_STAGING_001_APPROVAL_REGISTER.md)
  - [AAROGEN_STAGING_001_DEFECT_REGISTER.md](./AAROGEN_STAGING_001_DEFECT_REGISTER.md)

## PROVIDER-CLOSURE-001 · 20 December 2026

## PROVIDER-CLOSURE-001 · 20 December 2026

**PROVIDER-CLOSURE-001 is VERIFIED WITH LIMITATIONS** (migration head `0034_core_integrity_0034`; explicit `DISABLED`/`SYNTHETIC`/`SANDBOX`/`LIVE` provider modes & startup validation, real FCM HTTP v1 OAuth2 RS256 transport + Android `FcmLifecycleCoordinator`, Twilio SMS retry/signature verification, SMTP STARTTLS/SMTPS + header-injection guard, S3 `<=300s` presigned URLs, scanner fail-closed quarantine, `PaymentProviderAdapter`, provider status dashboard, `/api/v1/metrics` provider counters, and Prometheus/Grafana config files completed and verified via deterministic mocked HTTP/unit/integration suites; live external provider acceptance, live Redis, WSL, Docker Engine, deployed Prometheus/Grafana runtime, and physical devices remain **BLOCKED / NOT EXECUTED**; Production remains **BLOCKED**).

- **Regressions (all exit `0`):** `--backend-integration` (`68 passed, 1 skipped` [`redis-server`], includes `test_provider_closure_001.py` + `test_core_integrity_0034.py`), `--lab002` (`10 passed`), `--auth004` (`211 passed, 46 skipped` Python, `1 passed` clinical diagnostic, `32 passed` NestJS parity), `--vault002` (`98 passed`), `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS` + `DB_STATE_VERIFIED=PASS`), `run_production001_workload_and_e2e.py` (`CROSS_PLATFORM_FINANCE_E2E=PASS`, `METRICS_ENDPOINT=PASS`, `BACKUP_RESTORE=PASS`), `frontend-vite` (`tsc --noEmit`, `eslint`, `69 passed`, `vite build`), `apps/desktop` (`5` Vitest, `npm run build`, `10` Rust, `cargo clippy --offline -- -D warnings`), `apps/android` (`flutter analyze` `0` issues, `85 passed, 2 skipped`, `0.10.5+17`), `lab-gateway` (`6 passed`), `ruff --select S` (`0` errors), `staging_preflight.py --allow-testing` (`PREFLIGHT_OK`), `test_export_clean_source.py` (`3 passed`).
- **Android Artifact (`D:\AarogenDev\hp-local\artifacts\`, TEST ONLY):** `AAROGEN-PROVIDER-CLOSURE-001-debug-TEST-ONLY.apk` (`189,404,066` bytes, SHA-256 `A6AF5178BC473B9BF491C5463AEC05E9C0A76180BB5CB9E16848D992EEC52A85`).
- **Docs:** [Closure](AAROGEN_PROVIDER_CLOSURE_001_CLOSURE.md) · [Test Report](AAROGEN_PROVIDER_CLOSURE_001_TEST_REPORT.md) · [Approval Register](AAROGEN_PROVIDER_CLOSURE_001_APPROVAL_REGISTER.md) · [Defect Register](AAROGEN_PROVIDER_CLOSURE_001_DEFECT_REGISTER.md)

## NATIVE-ACCEPTANCE-001

## 20 December 2026 · local TEST ONLY

The active acceptance work uses head `0034_core_integrity_0034`, Flutter `0.10.5+17` and Tauri `0.4.6`. No new migration. The 0.4.4 settlement display defect was corrected in 0.4.5. The 0.4.6 build corrected the stale display version. Preserve the previous installers for evidence.

See the [verdicts](AAROGEN_NATIVE_ACCEPTANCE_001_CLOSURE.md), [tests](AAROGEN_NATIVE_ACCEPTANCE_001_TEST_REPORT.md), [workflow inventory](AAROGEN_NATIVE_ACCEPTANCE_001_WORKFLOW_MATRIX.md), [measurements](AAROGEN_NATIVE_ACCEPTANCE_001_PERFORMANCE.md), [defects](AAROGEN_NATIVE_ACCEPTANCE_001_DEFECT_REGISTER.md) and [build hashes](AAROGEN_NATIVE_ACCEPTANCE_001_ARTIFACTS.md). New evidence is appended at the end of this checkpoint.

Production remains BLOCKED. Preserve both Webpack caches, all eight storage junctions and existing user databases, backups, signing material and previous binaries. No provider onboarding, administrator retry, real financial operation or clinical activation is authorized by this checkpoint.

## CORE-INTEGRITY-0034 · 19 December 2026

**CORE-INTEGRITY-0034 is VERIFIED WITH LIMITATIONS** (migration `0034_core_integrity_0034`; all 14 financial, administrative, and identity-scope defects remediated and verified across disposable PostgreSQL 18.4, FastAPI, NestJS parity, Chromium Admin & Finance E2E, Android `0.10.4+16`, and Windows `0.4.3`; interactive emulator/installed-EXE GUI click-through, Docker Engine, WSL, live Redis, external providers, and physical devices remain **BLOCKED / NOT EXECUTED**; Production remains **BLOCKED**).

- **Regressions (all exit `0`):** `--backend-integration` (`62 passed, 1 skipped` [`redis-server`], `test_core_integrity_0034.py` + `test_core_closure_001_fix.py` + `test_tls_edge` PASS), `--lab002` (`10 passed` w/ `0034`), `--auth004` (`205 passed, 46 skipped` Python, `1 passed` clinical diagnostic, `32 passed` NestJS parity), `--vault002` (`98 passed`), `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS` + `DB_STATE_VERIFIED=PASS`), `run_production001_workload_and_e2e.py` (`CROSS_PLATFORM_FINANCE_E2E=PASS`, `METRICS_ENDPOINT=PASS`, `BACKUP_RESTORE=PASS`), `frontend-vite` (`tsc --noEmit`, `eslint`, `69 passed`, `vite build`), `apps/desktop` (`5` Vitest, `npm run build`, `9` Rust, `cargo clippy --offline -- -D warnings`), `apps/android` (`flutter analyze` `0` issues, `82 passed, 2 skipped`), `lab-gateway` (`6 passed`), `ruff --select S` (`0` errors), `staging_preflight.py --allow-testing` (`PREFLIGHT_OK`), `test_export_clean_source.py` (`3 passed`).
- **Artifacts (`D:\AarogenDev\hp-local\artifacts\`, TEST ONLY):** `AAROGEN-CORE-INTEGRITY-0034-debug-TEST-ONLY.apk` (`189,401,078` bytes), `AAROGEN-CORE-INTEGRITY-0034-DESKTOP.exe` (`12,492,288` bytes), `AAROGEN-CORE-INTEGRITY-0034-DESKTOP-setup.exe` (`3,549,633` bytes).
- **Register:** [AAROGEN_CORE_INTEGRITY_0034_DEFECT_REGISTER.md](AAROGEN_CORE_INTEGRITY_0034_DEFECT_REGISTER.md)

## CORE-CLOSURE-001-FIX · 17 December 2026

**CORE-CLOSURE-001-FIX is VERIFIED WITH LIMITATIONS** (migration `0033_core_closure_001_fix`, financial concurrency/branch isolation/ledger triggers/refund MFA governance, admin branch/grant/session-revocation workflows, native Android `0.10.3+15` & Windows `0.4.2` & Web UIs without manual UUID entry, `FcmHttpTransport`, metrics proxy-header hardening, and backup/restore invariants verified; interactive emulator/installed-EXE GUI click-through, Docker Engine, WSL, live Redis, external providers, and physical devices remain **BLOCKED / NOT EXECUTED**; Production remains **BLOCKED**).

- **Regressions (all exit `0`):** `--backend-integration` (`55 passed, 1 skipped` [`redis-server`], `test_core_closure_001_fix.py` + `test_tls_edge` PASS), `--lab002` (`10 passed` w/ `0033` downgrade/re-upgrade), `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS` + `DB_STATE_VERIFIED=PASS`), `run_production001_workload_and_e2e.py` (`CROSS_PLATFORM_FINANCE_E2E=PASS`, `METRICS_ENDPOINT=PASS`, `BACKUP_RESTORE=PASS`), `frontend-vite` (`typecheck`, `lint`, `69 passed`, `vite build`), `apps/desktop` (`5` Vitest, `npm run build`, `9` Rust, Clippy), `apps/android` (`flutter analyze` `0` issues, `finance001_test` PASS, `0.10.3+15` universal + split-ABI APKs built), `lab-gateway` (`6 passed`), `ruff --select S` (`0` errors), `staging_preflight.py --allow-testing` (`PREFLIGHT_OK`), `test_export_clean_source.py` (`3 passed`).
- **Register:** [AAROGEN_CORE_CLOSURE_001_DEFECT_REGISTER.md](AAROGEN_CORE_CLOSURE_001_DEFECT_REGISTER.md)

## CORE-CLOSURE-001 · 17 December 2026

**CORE-CLOSURE-001 is VERIFIED WITH LIMITATIONS** (all 12 source-audit defects remediated and regression-tested against disposable PostgreSQL 18.4 at migration `0032_core_closure_001`; Docker Engine, WSL, live Redis, external providers, interactive Windows GUI click-through, and physical Android device remain **BLOCKED / NOT EXECUTED**).

- **Phase A (Financial Correctness):** Serialized invoice capture/refunds with `pg_advisory_xact_lock`, added `finance_reconciliation_exceptions` (`0032_core_closure_001`), bound idempotency keys to `(tenant, invoice, actor, amount)`, isolated synthetic payment/webhook routes to `ENVIRONMENT == "testing"`, removed `SECRET_KEY` fallback (`get_synthetic_webhook_secret()`), added `branch_id` scope enforcement, enforced `UNDER_REVIEW` prior to refund approval, and distinguished original/paid/refunded/net/outstanding on receipts.
- **Phase B (Admin Correctness):** Replaced raw `JSON.stringify` in `AdminPortal.tsx` with searchable, paginated, interactive UI queues; enforced lab owner & doctor self-submission checks, state-machine transition guards, derived support requester role + `/support/my-tickets`, and `SECURITY_OPERATIONS` protection for platform admin changes. Driven end-to-end in real Chromium (`run_admin001_chromium.py`: `CHROMIUM_ADMIN001_E2E_PASS` + `CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS`).
- **Phase C–E (Clients, Staging, Metrics & Durable Callbacks):** Added `didUpdateWidget` cleanup, stable attempt idempotency keys, and extended receipt fields in `finance_screen.dart` (`0.10.2+14`); fixed duplicate `cap_drop` & aligned `postgres:18.4-alpine` in `docker-compose.yml`; added strict duplicate-key YAML check in `staging_preflight.py`; mounted finance & admin routes in `integration.py`; restricted `/api/v1/metrics` to loopback/testing + Nginx `deny all`; added DB-backed `verify_and_record_durable_callback` (`provider_callback_nonces`).
- **Regressions (all exit `0`):** `--backend-integration` (`51 passed, 1 skipped` [`redis-server`], `test_core_closure_001.py` + `test_tls_edge` PASS), `--lab002` (`10 passed` w/ `0032` downgrade/re-upgrade), `--auth004` (`203 passed, 34 skipped` + `1` clinical diagnostic + `32` NestJS parity), `--vault002` (`98 passed`), `run_admin001_chromium.py` (`PASS`), `run_production001_workload_and_e2e.py` (`PASS`), `frontend-vite` (`69 passed`, `vite build`), `frontend` (`next lint`, `tsc`), `apps/desktop` (`5` Vitest, `9` Rust, Clippy), `apps/android` (`82 passed, 2 skipped`), `lab-gateway` (`6 passed`), `ruff --select S` runtime (`0` errors), `test_export_clean_source.py` (`3 passed, 73 subtests`).
- **Defect Register:** [AAROGEN_CORE_CLOSURE_001_DEFECT_REGISTER.md](AAROGEN_CORE_CLOSURE_001_DEFECT_REGISTER.md)

## RELEASE-READINESS-001 + PRODUCTION-001 · 16 December 2026

**RELEASE-READINESS-001 and PRODUCTION-001 are VERIFIED WITH LIMITATIONS** (Production Activation **BLOCKED** pending [AAROGEN_PRODUCTION_001_APPROVAL_REGISTER.md](AAROGEN_PRODUCTION_001_APPROVAL_REGISTER.md)).

- **Android (`0.10.1+13`):** Built universal (`189,388,850` bytes), `arm64` (`108,336,401`), `armv7` (`85,495,587`), `x86_64` (`94,459,062`) APKs + `.aab` (`95,370,345`) on `D:\AarogenDev\hp-local\artifacts\`; verified `libflutter.so` + plugin `.so`s across all ABIs; installed & launched `x86_64` on `Medium_Phone_API_37.0` (`APP_PID=2477`); `flutter analyze` (`0` issues), `flutter test` (`82 passed, 2 skipped`).
- **Windows Desktop (`0.4.1`):** Added `FinanceRefundRequest`, `FinanceRefundReview`, `FinanceRefundApprove`, `FinanceSettlementImport`, `FinanceSettlementResolve` in `commands.rs` & `operations.tsx` (preserving `RECEPTIONIST` denial); `cargo test --offline` (`9 passed`), `cargo clippy --offline -- -D warnings` (exit `0`), Vitest (`5 passed`). Built unsigned `AAROGEN-PRODUCTION-001-DESKTOP.exe` (`17,954,304` bytes) & `-setup.exe` (`4,366,667` bytes).
- **Monitoring, Preflight & Benchmark:** Implemented `/api/v1/metrics`, `scripts/staging_preflight.py`, and `backend/tests/run_production001_workload_and_e2e.py` (`CROSS_PLATFORM_FINANCE_E2E=PASS`, `METRICS_ENDPOINT=PASS`, `BACKUP_RESTORE=PASS` in `0.41s`/`1.52s`, `p50`/`p95` latencies `2.59–14.89 ms`).
- **Full Regressions (exit `0`):** `--backend-integration` (`48 passed, 1 skipped`, Nginx HTTPS PASS), `--lab002` (`10 passed`), `--auth004` (`203 passed, 34 skipped` Python, `1 passed` clinical diagnostic, `32 passed` NestJS parity), `--vault002` (`98 passed`), `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS`), `frontend-vite` (`69 passed`, `vite build`), `frontend` (`next lint`, `tsc`), `lab-gateway` (`6 passed`), `ruff --select S` runtime (`0` errors), `test_export_clean_source.py` (`3 passed, 73 subtests`).
- **Docs:** [RELEASE-READINESS-001](AAROGEN_RELEASE_READINESS_001.md) · [PRODUCTION-001 Closure](AAROGEN_PRODUCTION_001_CLOSURE.md) · [Test Report](AAROGEN_PRODUCTION_001_TEST_REPORT.md) · [Approval Register](AAROGEN_PRODUCTION_001_APPROVAL_REGISTER.md)

## SECURITY-002-FINAL + SECURITY-003 · 16 December 2026

**SECURITY-002-FINAL and SECURITY-003 are VERIFIED WITH LIMITATIONS** (isolated PostgreSQL 18.4 at migration `0031_admin_001`, local Nginx HTTPS `1.30.9`, CycloneDX SBOMs, hardened CI/CD & Docker Compose; Docker Engine, WSL, live Redis, hosted WAF/KMS/cloud, live providers, and physical devices remain **BLOCKED / NOT EXECUTED**).

- **Ruff Runtime SAST (`0` errors):** Hardened `backend/app/phr/file_validation.py` (`ALLOWED_UPLOAD_MIMES`), `backend/app/phr/object_store.py` (logged `abort_multipart_upload` cleanup warning), and documented `models.py`/`auth.py`/`auth_service.py` + `lab-gateway/tests/test_gateway002.py` (`S101`). `ruff.exe check --no-cache --select S backend\app lab-gateway\aarogen_gateway` exited `0`.
- **Nginx Local HTTPS Restored:** Added `BIFIX_NGINX=D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe` to `scripts/Use-AarogenDev.ps1`. `--backend-integration` passed `48 passed, 1 skipped` (`redis-server`), with `test_tls_edge` passing TLS, CSP, cache, and `429` rate-limiting checks.
- **Financial & ABI Closure:** Added dual-control refunds & settlement reconciliation to `frontend-vite/src/pages/lab/LabFinancePage.tsx`. Verified `AAROGEN-SECURITY-002-debug.apk` (`102,930,246` bytes) is x86_64-only for `libflutter.so` (explaining size vs `189.38 MB` universal build) and launched cleanly on `Medium_Phone_API_37.0` (`APP_PID=2469`).
- **SECURITY-003 Infrastructure & Supply Chain:** Hardened `.github/workflows/security.yml` and `infrastructure/docker/docker-compose.yml` (removed `MIGRATION_DATABASE_URL` from runtime `backend`); generated 8 CycloneDX 1.5 SBOMs in `infrastructure/sbom/`; local regex secret scan across `5,255` files returned `0` hits.
- **Full Regressions (exit `0`):** `--backend-integration` (`48 passed, 1 skipped`), `--lab002` (`10 passed`), `--auth004` (`203 passed, 34 skipped` Python, `1 passed` clinical diagnostic, `32 passed` NestJS parity), `--vault002` (`98 passed`), `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS`), `frontend-vite` (`69 passed`, `vite build`, `0` npm prod vulns), `frontend` (`next lint`, `tsc`, `0` npm prod vulns), `apps/desktop` (`5 passed` Vitest, `9 passed` Rust, Clippy exit `0`, `0` npm prod vulns), `lab-gateway` (`6 passed`), `scripts/test_export_clean_source.py` (`3 passed, 73 subtests`).
- **Next Recommended Milestone:** **PRODUCTION-001 — Approved Staging Deployment, Hosting & Operational Readiness**.
- **Docs:** [SECURITY-002-FINAL Closure](AAROGEN_SECURITY_002_FINAL_CLOSURE.md) · [SECURITY-003 Closure](AAROGEN_SECURITY_003_CLOSURE.md) · [SECURITY-003 Test Report](AAROGEN_SECURITY_003_TEST_REPORT.md) · [Android ABI](AAROGEN_ANDROID_ABI_VERIFICATION.md)

## FINANCE-001-FINAL + ADMIN-001-FIX + SECURITY-002 · 15 December 2026

**FINANCE-001-FINAL, ADMIN-001-FIX, and SECURITY-002 are VERIFIED WITH LIMITATIONS** (isolated PostgreSQL 18.4 at migration `0031_admin_001` and synthetic/offline client builds; live providers, Docker Engine, WSL, live Redis, physical devices, and production remain **BLOCKED**).

- **Android (`0.10.0+12`):** `apps/android/lib/features/patient/finance_screen.dart` (`PatientFinanceView`) wired into `patient_dashboard.dart` (`Billing & Receipts`). `flutter analyze` (0 issues), `flutter test` (`82 passed, 2 skipped`). Debug APK `apps/android/build/verified/AAROGEN-SECURITY-002-debug.apk` (`102,930,246` bytes, SHA-256 `89D1F5D4BA9EBA1EBF6A606DF425D38688F1466934A9CC19F5196134C8608852`, v2 signature verified).
- **Windows Desktop (`0.4.0`):** Added `FinanceSummary` (`OWNER`, `BRANCH_ADMIN`, `RECEPTIONIST`) and `FinanceLedger` (`OWNER`, `BRANCH_ADMIN` only; `RECEPTIONIST` denied) in `apps/desktop/src-tauri/src/commands.rs` and `apps/desktop/src/operations.tsx`. `cargo test --offline` (`9 passed`), `cargo clippy --offline -- -D warnings` (exit `0`), Vitest (`5 passed`), `npm audit --omit=dev` (0 vulnerabilities). Unsigned `TEST ONLY` artifacts: `AAROGEN-SECURITY-002-DESKTOP.exe` (`17,829,888` bytes, SHA-256 `452FFE36575EA702E6D182D1557B606D344408F55D936550781EC551D4632CC7`) and `AAROGEN-SECURITY-002-DESKTOP-setup.exe` (`4,344,984` bytes, SHA-256 `56E97BE61E9BF3DA8FE46090655DC9DB98CC3754F49046BDCA8A2304BF05C3E8`).
- **Chromium Admin & Web Financial E2E (`backend/tests/run_admin001_chromium.py`):** Verified unauthenticated `/admin` redirect to `/login`, ordinary patient `/patient/billing` access and `/admin` denial, and Platform Admin TOTP MFA-gated rendering of `/admin`, `/admin/laboratories`, `/admin/finance`, `/admin/security`, and `/admin/health` (`CHROMIUM_ADMIN001_E2E_PASS`).
- **Full Regressions & Scans:** `--backend-integration` (`47 passed, 2 skipped`), `--auth004` (`203 passed, 34 skipped` Python, `1 passed` clinical diagnostic, `32 passed` NestJS parity), `--vault002` (`98 passed`), `frontend-vite` (`69 passed`, `vite build` exit `0`, `npm audit --omit=dev` 0 vulnerabilities), `frontend` Next.js (`next lint` + `tsc --noEmit` + `npm audit --omit=dev` exit `0`), `lab-gateway` (`6 passed`), `scripts/test_export_clean_source.py` (`3 passed, 73 subtests`). `ruff --select S` found 23 items (6 in `backend/app`, 17 `S101` in `lab-gateway/tests`); `bandit`, `semgrep`, `gitleaks`, `pip-audit`, `cargo-audit` not installed locally.
- **Next Recommended Milestone:** **SECURITY-003 — Cloud and Infrastructure Security**.
- **Docs:** [SECURITY-002 Closure](AAROGEN_SECURITY_002_CLOSURE.md) · [Test Report](AAROGEN_SECURITY_002_TEST_REPORT.md) · [Admin E2E](AAROGEN_ADMIN_001_FIX_E2E_REPORT.md) · [Finance Closure](AAROGEN_FINANCE_001_FINAL_CLOSURE.md)

## ANDROID-002 · 10 December 2026

Baseline audited before source changes. Existing patient SMS challenge and enrollment, password email reset, live bearer session and server role contracts will be reused. The existing phone verification column can be exposed additively. Scope remains disposable and synthetic for testing. [Baseline audit](AAROGEN_ANDROID_002_AUDIT.md)

Implemented native phone verification and both recovery flows. Added sanitized OTP status and resend metadata, additive profile verification, authorization and session handling changes, plus the disposable provider capture and Android integration tests. No migration. Verification is running. The branch review passed six tests. Next run `python -u backend-nest/test/run_parity.py --android002`, then repeat with `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554` and build the debug APK. [Implementation](AAROGEN_ANDROID_002_IMPLEMENTATION.md)

Analyzer passed with 20 Flutter tests. Both live Dart HTTP cases passed against disposable PostgreSQL. LAB-002 passed eight scenarios, branch review passed six, and the Vite rerun passed all 63. The emulator suite and remaining backend reruns are active. The next command after verification is `flutter build apk --debug --no-pub` from `apps/android`. [Verification](AAROGEN_ANDROID_002_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_002_APK_BUILD.md)

The latest disposable backend phase passed 30 targeted cases, and VAULT-002 passed all 98 after a fresh-cluster retry. AUTH-004 found and isolated a NestJS wire-parity gap, which was corrected in the read-only profile projection and its column allowlist. The full parity retest and emulator builds are running.

AUTH-004 rerun exited 0 with 167 Python passes, 31 skips, one clinical diagnostic pass and 32 Nest parity passes. The API 37 Android rerun passed all four device cases after fixing the synthetic mailbox path. The normal APK build is running. Next validate its APK signature, SHA-256, package metadata, emulator install and launch and equality of the installed file. Preserve the separate ANDROID-001 artifact.

**ANDROID-002 is PARTIAL overall.** Software and emulator acceptance are complete using disposable infrastructure and synthetic SMS and email. Approved live provider configuration and delivery receipt testing remain pending. The normal signed debug APK built, displayed on API 37 and matched the installed SHA-256 `24766c95ff065480e0bfd6174098f18c8ab79b1c7765e6242dee3688833f020b`. The ANDROID-001 artifact hash was preserved. No migration was added. For a repeat run, set `PG_BINDIR` to the PostgreSQL 18 binary directory, set `AAROGEN_ANDROID_TEST_EMULATOR=emulator-5554` and execute `python -u backend-nest/test/run_parity.py --android002` from the repository root. ANDROID-003 is the next development milestone. [APK](AAROGEN_ANDROID_002_APK_BUILD.md) · [Remaining work](AAROGEN_ANDROID_002_REMAINING_WORK.md)

## ANDROID-001 · 10 December 2026

Repository audit and native scaffold are complete. `apps/android/` contains the Flutter shell, approved logo and launcher assets, Android network policies, session and API services, role selection and the first patient dashboard. Backend routes and both web frontends were preserved. The SDK resolved `http`, `flutter_secure_storage`, `url_launcher` and Flutter localization and test libraries.

Flutter 3.50.2, Dart 3.14.2, Java 25 and the API 37 emulator were verified. The emulator booted as `emulator-5554`. The first debug build stopped at the Gradle distribution fetch. Recovery used the verified Gradle distribution and the completed user-local Android SDK.

**ANDROID-001 is VERIFIED.** Static analysis is clean. The local suite passed 13 tests and skipped the opt-in live case. The `--android001` runner passed the live native bearer case and all three Android device cases on `emulator-5554` against temporary PostgreSQL at revision `0024_lab002_access_enforcement`. The LAB-002 regression rerun passed eight tests. The normal debug APK built, passed SHA-256 and signature verification, and displayed on the API 37 emulator. The app build is preserved at `apps/android/build/verified/AAROGEN-ANDROID-001-debug.apk`. ANDROID-002 is the next milestone for full authentication and backend integration. [Test evidence](AAROGEN_ANDROID_001_TEST_REPORT.md) · [APK](AAROGEN_ANDROID_001_APK_BUILD.md)

## LAB-002-FINAL-CLOSURE · 10 December 2026

Software verdict is **Verified with limitations**. Migration `0024_lab002_access_enforcement` passed the disposable upgrade, downgrade and re-upgrade rehearsal. The runner also preserved a populated 0023 snapshot and analyzer binding. Eight LAB-002 scenarios passed, including Chromium signed release and patient and doctor decryption, policy activation concurrent with competing releases, home custody and collector RLS. [Closure test report](AAROGEN_LAB_002_FINAL_TEST_REPORT.md)

AUTH-004 Python 162 passed and 31 skipped, clinical diagnostic 1 passed, Nest parity 32 passed, branch review 6 passed, VAULT-002 98 passed and Vite 63 passed. Vite compile, lint and build and Next.js compile and lint passed. Reproduce the laboratory run from `backend-nest` with `PG_BINDIR` set to `D:\Program Files\PostgreSQL\18\bin` and `python -u test/run_parity.py --lab002`.

Independent review is next. Slot utilization remains disabled pending reliable historical capacity data. Clinical amendments, production SOP approval and operational validation remain pending. [Closure](AAROGEN_LAB_002_FINAL_CLOSURE.md)

## LAB-002-FINAL · isolated verification, 10 December 2026

The six-scenario LAB-002 suite passed on a disposable PostgreSQL cluster at migration 0022. It checked named technician processing, independently approved TEST ONLY QC, on-site pathologist verification, deterministic PDF generation, patient decryption and competing releases (one winner). The home visit scenario tracked collection through handoff and laboratory receipt. Chromium covered patient, reception and doctor ordering. AUTH-004 finished with 162 passes and 31 skips, its clinical alert check passed, branch review passed six tests, and VAULT-002 passed 98. The remaining browser verification is the assigned bench and on-site signing flow through patient decryption. See the final E2E report for subsequent runs.

## Earlier LAB-002-FINAL checkpoint

Added scoped bench receipt, rejection and result entry using an accepted PROCESS handoff. Added QC policy migration 0022 from verified head 0021, named grants, analyzer binding, versioned rules, evidence and clinical release endpoints. Real clinical SOP values have not been supplied. All configuration must be explicit. The disposable synthetic policy tests and end-to-end release are the next verification steps. Files in backend/app/booking, backend/app/api/v1/qc.py and diagnostics.py, backend/tests/lab002_acceptance.py, lab002_browser.py and frontend/e2e/lab002-browser.mjs contain the changes.

## LAB-002 · 10 December 2026

The latest checkpoint is the real Chromium acceptance run through collection, invoice and payment. The booking migration passed upgrade/downgrade/upgrade. Resume at the named clinical work handoff and verify that only the case-authorized pathologist can release the PDF to the patient's history. Reproduce with python -u test/run_parity.py --lab002 from backend-nest. [Acceptance evidence](AAROGEN_LAB_002_TEST_REPORT.md) · [Outstanding work](AAROGEN_LAB_002_REMAINING_WORK.md)

## Directory, slots and intake

Added isolated revision 0021, booking contracts, scheduling service, API, patient appointment form and disposable acceptance runner. The API writes orders through the shared FastAPI function with caller-owned commit and booking price snapshots. The first PostgreSQL rehearsal identified a privilege failure defining a function-level custom setting. The migration now saves and restores the transaction setting explicitly. Next check is the disposable upgrade/downgrade/upgrade and API suite.

## Takeover

Verified the 0020 Alembic head, reviewed the existing portal, billing, identity and branch governance paths and ran the branch, Next.js and Prisma baseline checks. See AAROGEN_CODEX_TAKEOVER_AUDIT.md. No migration at this point. Next task was isolated directory, branch scheduling and appointment persistence. PostgreSQL executable directory is D:\Program Files\PostgreSQL\18\bin. Use backend-nest/test/run_parity.py with disposable databases.

## ANDROID-003 · Contract audit · 11 December 2026

Native account and role selection carry forward from ANDROID-002. FastAPI exposes patient card, history, orders, profiles and consent. Booking and its encrypted reports use a distinct LAB-002 sandbox application. Native patient implementation is in progress. Production remains gated.

## ANDROID-003 · Implementation and local tests · 11 December 2026

The native patient workspace now has a real Health Card QR, LAB-002 booking screens, medical records, profile, consent and access history. Added a scoped PHR document list and preview, browser-compatible encrypted key backups and native PDF rendering. The 25 local Flutter tests pass, including report bytes generated by the existing Python cryptographic helpers and tamper rejection. The baseline LAB-002 suite passed all eight scenarios. Running the live Android interoperability scenario and the existing regression suites before APK verification.

## ANDROID-003 · Sandbox and emulator acceptance · 11 December 2026

The final disposable LAB-002 suite passed all eight scenarios, including emulator-5554 booking changes, exact retry, browser backup import, actual report decryption, native PDF display, cleanup, vault lock and sign-out. Flutter formatting and analysis are clean. Twenty-six Flutter tests passed and the two opt-in native HTTP account tests passed through ANDROID-002. AUTH-004 passed 167 Python tests, its independent clinical diagnostic and 32 Nest parity tests. Branch review passed six, VAULT-002 passed 98, Vite passed 63 and Next.js TypeScript passed. No new database migration.

Reproduce the device case with AAROGEN_ANDROID003_EMULATOR=emulator-5554 and python -u backend-nest/test/run_parity.py --lab002. The signed versioned artifact is being rebuilt with fixed loopback debug endpoints after removing the temporary test configuration. Main API consent, device PHR upload/download, first native key enrollment and QR scanner round-trip are still open. See [implementation report](AAROGEN_ANDROID_003_IMPLEMENTATION_REPORT.md), [test report](AAROGEN_ANDROID_003_TEST_REPORT.md) and [APK build](AAROGEN_ANDROID_003_APK_BUILD.md).

## ANDROID-003 · Signed debug APK verified · 11 December 2026

The normal build at apps/android/build/verified/AAROGEN-ANDROID-003-debug.apk is 194,789,162 bytes, package com.aarogen.health, version 0.3.0+3, Android Debug v2 signed. SHA-256 ac26be9becc5ea0ce9c2d5aa6609de5c5ab2f0d8aefc58ed870d3fab00696fa2 matched the installed base APK on emulator-5554. Android displayed the cold launch after 27.161 seconds. Both prior APK checksums matched. The debug artifact uses the loopback service ports documented in the APK record.

Software verdict PARTIAL. Finish device PHR upload/download, live main-app consent actions, native first key enrollment and export, and the QR scanner round-trip before marking ANDROID-003 sandbox verified. Physical-device acceptance, live providers, production infrastructure, independent security and clinical approvals remain open. No Android-004 or Android-005 work started.

## ANDROID-003-FIX · closure in progress · 11 December 2026

PHR request and download handling, consent refresh, first key enrollment recovery, encrypted export cleanup, staff scanner and explicit environment validation are implemented. Exact source and API contracts are recorded in AAROGEN-ANDROID-003-FIX-AUDIT.md. No schema migration. The x86-64 debug preflight compiled Mobile Scanner 7.5.0. Branch review passed six tests and Flutter passed 29 local tests. The first native fixture strategy exceeded the Windows command-line limit. Its replacement sends synthetic inputs through the debug app’s private mailbox over ADB. Main FastAPI and PHR device closure, existing regressions, final release of the debug artifact and checksum verification are in progress.

The seven ANDROID-003-FIX deliverables are present. The universal debug APK installed and launched on API 37 with the published checksum. Separate device runs covered PHR, consent, enrollment, encrypted backups, QR resolution and signed reports. The Vite suite passed 63 of 63. The combined confirmation compiled the integration APK but the API 37 installer exceeded the host deadline. Earlier checkpoint verdict: **PARTIAL**. Physical-device testing is **NOT EXECUTED**. [Acceptance evidence](AAROGEN-ANDROID-003-FIX-TEST-REPORT.md) · [APK verification](AAROGEN-ANDROID-003-FIX-SHA256.md)

## Project Synchronization & ANDROID-004 Readiness · 12 December 2026

Reconciled `ANDROID-003-FIX` (`com.aarogen.health`, `0.3.1+4`) status to **VERIFIED WITH LIMITATIONS** (Software, Disposable Backend, and Emulator Acceptance: API 30 full closure suite passed `316.59s`, API 37 `LAB-002` passed `8/8`, universal APK `cce656cc7c4ba0d85b85f05c9995af5a9ace6c7b6b0d341017d7646fda1b9a6e` verified with `apksigner` and `Get-FileHash`; physical-device testing remains **NOT EXECUTED**). Added reproducible clean source-export script (`scripts/export_clean_source.py`, `3001` entries, `12.31 MB`, `testzip()` PASS), synchronized `AAROGEN_COMPLETE_REMAINING_WORK_MATRIX.md`, audited production integration gaps (sandbox routers unmounted, `docker-compose.yml` PostgreSQL 16 vs 18.4 skew, Next.js vs Vite selection, mock notifications), and prepared `ANDROID-004` Doctor App readiness (`AAROGEN_ANDROID_004_READINESS.md`). Next implementation task: **ANDROID-004 (Native Doctor App in `apps/android/lib/features/doctor/`)**. [Current status](AAROGEN_PROJECT_CURRENT_STATUS.md) · [Closure](AAROGEN_ANDROID_003_FIX_CLOSURE.md) · [Remaining work matrix](AAROGEN_COMPLETE_REMAINING_WORK_MATRIX.md) · [ANDROID-004 readiness](AAROGEN_ANDROID_004_READINESS.md)

## SECURITY-001 · 12 December 2026

Completed defense-in-depth hardening (**VERIFIED WITH LIMITATIONS**) without weakening authentication, CSRF, consent, or PostgreSQL RLS:
- **Backend:** Added `SafeLoggingMiddleware` security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `HSTS` in prod/staging), disabled Swagger/ReDoc/OpenAPI in `production`, added `TrustedHostMiddleware` with explicit `ALLOWED_HOSTS` (wildcard blocked in prod/staging), added `password_needs_rehash()` for Argon2id, and prepared `REDIS_URL`.
- **Android / Infrastructure / Export:** Added R8 release minification/shrinking + `proguard-rules.pro` and `SecurityIntegrityPolicy` (`apps/android/lib/app/integrity_policy.dart`), hardened `docker-compose.yml` (`no-new-privileges:true`, `cap_drop: ALL`), expanded `nginx.conf` `auth_rate_limit`, and hardened `scripts/export_clean_source.py`.
- **Verified Post-Edit:** `run_parity.py --auth004` (`173 passed, 31 skipped`, `1/1` clinical diagnostic, `32/32` Nest parity), `test_security_001_hardening.py` + `test_logging.py` (`11/11`), `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (`31 passed, 2 skipped`), and `npm audit --omit=dev` (`0` prod vulns). Privileged MFA, live Redis rate limiting, CI scanners (`bandit`/`pip-audit`/`semgrep`/`gitleaks`/`trivy`/`ZAP`/`MobSF`), production SPKI pins, Play Integrity, and physical-device acceptance remain open. [Audit](AAROGEN_SECURITY_001_AUDIT.md) · [Test Report](AAROGEN_SECURITY_001_TEST_REPORT.md)

## SECURITY-001-FIX · 12 December 2026

Closed confirmed SECURITY-001 implementation gaps and built the security-hardened Android debug APK (**Software security implementation: VERIFIED WITH LIMITATIONS**; **Production release readiness: BLOCKED**):
- **Auth & MFA:** Wired transparent Argon2id rehashing on successful login (`backend/app/services/auth_service.py`) and implemented privileged TOTP MFA (`backend/app/core/mfa.py`, `0025_security_001_mfa.py`, `/mfa/enroll`, `/mfa/activate`, `/mfa/verify`, `/mfa/disable`) with AES-256-GCM secret encryption, HMAC-SHA256 single-use recovery codes, `last_used_step` replay prevention, 5-attempt lockout (`429`), session revocation on disable, and audit logging.
- **Distributed Rate Limiting:** Implemented atomic asyncio RESP2 Redis limiter (`backend/app/core/rate_limit.py`: `MULTI/INCR/EXPIRE NX/TTL/EXEC`) with fail-closed and PostgreSQL `ip_rate_limits` fallback.
- **Android TLS Pinning & Integrity:** Implemented real ASN.1 DER X.509 SPKI SHA-256 pinning (`apps/android/lib/app/pinned_http_client.dart`) verified against a live local OpenSSL HTTPS server, plus native `aarogen/integrity` MethodChannel signals (`MainActivity.kt`), and built `apps/android/build/verified/AAROGEN-SECURITY-001-FIX-debug.apk` (`213,732,157` bytes, SHA-256 `9b8ee1f2cb709c1e4426c0db3a42e9cd6af71b7073277fc458b3e4eda2e7006e`, all 7 prior APKs preserved).
- **CI Security Gates:** Added `.github/workflows/security.yml` (`bandit`, `pip-audit`, `npm audit --omit=dev`, `gitleaks`, `export_clean_source.py`). Local host SAST/DAST binaries, Play Integrity API, production SPKI pins, emulator install/launch of the new APK, and physical-device acceptance remain open (`NOT EXECUTED` / `BLOCKED`). [Audit](AAROGEN_SECURITY_001_FIX_AUDIT.md) · [Test Report](AAROGEN_SECURITY_001_FIX_TEST_REPORT.md)


## ANDROID-004 | Doctor workspace | phase 0 and security gate

Codex is integrating Antigravity's SECURITY-001-FIX. Preserve prior changes and packages. See AAROGEN_ANDROID_004_AUDIT, API_MATRIX and SECURITY_GATE. Added session-level MFA checks in backend/app/api/doctor_access.py, v1 auth, doctors, clinical_entries and booking/app.py, plus real MFA fixture updates. AUTH-004 disposable regression exited 0 including Nest 32 passed. Next wire protected Flutter routing, challenge handling and the browser, then exercise native workflows against LAB-002. No new APK yet. No production activation or clinical defaults.


### ANDROID-004 | phases 1-4 and protected transport

Added DoctorRepository, DoctorVault, consent-specific filtering, main order history, Google-independent device signals, native TLS socket validation before sending requests, Vite MFA prompt and LAB-002 MFA plus private Android test handoff. Branch review exit 0 and LAB-002 8 passed on disposable PostgreSQL. AUTH recheck, Vite and VAULT in progress. Next finish native screens, verify denial paths, run emulator and build 0.4.0+5. Prior APKs unchanged.


### ANDROID-004 | phases 5-13 | native workflow implementation

apps/android/lib/features/doctor now includes the access panel, dashboard, consent, history, clinical and lab review forms, vault, MFA settings and private PDF path. Added Hindi strings, shared binding checks in report_crypto, and integration_test/doctor004_test.dart. No QR resolution, prescription signing, drafts or scheduling enabled. Next typecheck and lint exited 0. AUTH recheck 177 passed / 31 skipped, diagnostic 1, Nest 32. Vite 52/63 initially, resolved missing MFA fixture, rerun 63/63. VAULT initial 97/98 on the historical 0019 schema, installed the isolated MFA fixture before the reference snapshot, rerun 98/98 with unchanged ACLs. First Flutter analysis failed on braces and one stale import, corrected and awaiting rerun. Flutter unit 32 passed with 2 separate live runner skips. Emulator doctor004 run started. Next verify all new tests, patient emulator regressions, debug APK and final evidence. No production changes.


### ANDROID-004 | phase 14 | acceptance in progress

New backend/tests/lab002_acceptance.py doctor session, scope, revocation, persisted history and simultaneous duplicate tests passed in isolation. First emulator run ended with the doctor test still waiting after 10 minutes, 8 other LAB-002 tests passed. Added stage markers and bounded screen waits in apps/android/integration_test/doctor004_test.dart and retried with pytest capture disabled. Chromium reached signed release, sharing and revocation. Flutter suite now 40 passed, 2 separate runner skips. The previous OpenSSL test silently returned on certificate-generation failure. A private configuration now makes that failure fatal and confirms a mismatched socket sends zero requests. Next typecheck and lint passed after adding the second portal gate. AUTH-004 rerun 177 passed, 31 VAULT skips, diagnostic 1, Nest 32. Next resolve device acceptance and run the patient suites. Previous security APK independently measured versionCode 4, versionName 0.3.1. No production signing.


### ANDROID-004 | resumed acceptance

Previous session ended during the API 30 renderer retry. No package was copied over earlier artifacts. Recreated the disposable PostgreSQL fixture and started a new test-only emulator run. Last completed checks include flutter analyze --no-pub (clean), 40 Flutter tests and both separate live contract tests via --android002 (30 Python tests). Reuse this evidence and verify the native doctor PDF, patient regressions, packaged build and final documentation. Keep production blocked.


### ANDROID-004 | native doctor acceptance passed

The previous launch stalled on the software graphics stack. Debug manifest opts out of Impeller. Subsequent runs reached signed report verification. A network error on the local ADB tunnel and a 90 pixel PDF overflow surfaced on separate runs. Local HTTP requests now avoid persistent sockets. PrivatePdf reserves page-control space within the available height. The real signed payload is now verified before testing corrupted copies. The isolated emulator-5556 run via AAROGEN_ANDROID004_EMULATOR, PYTEST_ADDOPTS=-s and --lab002 passed all 9 backend cases including the Flutter doctor test (1 passed). Timing was 501.30 s for the suite. Confirmed the real PDF rendered and cleared. Flutter analysis clean, 43 tests passed with both live tests covered separately. Next run --android003-fix with AAROGEN_ANDROID003_FIX_EMULATOR, then --lab002 with AAROGEN_ANDROID003_EMULATOR and build final debug APK. These integration builds have a separate entry point from the packaged app.


### ANDROID-004 | patient regression and package preparation

Patient app TEST ONLY home quote, appointment, duplicate booking, cancellation, history, browser key and PDF rendering passed through --lab002 with AAROGEN_ANDROID003_EMULATOR=emulator-5556 and PYTEST_ADDOPTS='-s -k chromium' (1 selected case passed, 8 deselected, 425.47 s). The full nine cases were covered on the doctor run. API 30 did not support the initial camera flag reset in --android003-fix. Added a compatibility check for an already denied, promptable permission. The real system permission dialog and denial remain required. Retrying the full PHR and process-restart test including initial doctor key enrollment. No physical device available.


### ANDROID-004 | phase 15 complete and phase 16 started | 12 December 2026

Full --android003-fix API 30 run passed 1 in 574.22s with 6 warnings. Both Flutter invocations passed including backup interoperability, Android Doctor key proof and rejection of re-enrollment. backend/tests/android003_fix_acceptance.py handles a missing clear-permission-flags command by checking the denied and non-fixed state, retaining the mandatory real denial. The new Doctor test is in apps/android/integration_test/patient003_fix_test.dart. Build of 0.4.0+5 debug is running. Next verify package, signature, installed bytes and launch, then run backend/tests/android004_apk.py through --lab002 in installed mode on the disposable emulator. Do not replace any earlier verified artifact or enable production.


### ANDROID-004 | phase 16 | installed acceptance underway

Debug APK 0.4.0+5, com.aarogen.health, 213698802 bytes. Android Debug v2 verified. Local and emulator SHA-256 ec08c04cad6624e7b911deac48622d99ed18a0ac1006f565134a93982e7e35ce. See AAROGEN_ANDROID_004_APK_BUILD.md. The launch wait timed out twice, but ActivityTaskManager recorded 27.354 s and 20.598 s and the welcome UI appeared. backend/tests/android004_apk.py now observes the actual accessible UI and keeps credentials out of host arguments. Running --lab002 with AAROGEN_ANDROID004_INSTALLED=1, AAROGEN_ANDROID004_EMULATOR=emulator-5556 and PYTEST_ADDOPTS="-s -k chromium". No new build is needed. Record the result before final verdicts. Physical devices and production remain outside this test.


### ANDROID-004 | phases 16 and 17 | 12 December 2026 | STOP after this milestone

**VERIFIED WITH LIMITATIONS** for the supported software, isolated security checks and emulator workflows. See [full A to Z handoff](AAROGEN_ANDROID_004_CLOSURE.md), [test report](AAROGEN_ANDROID_004_TEST_REPORT.md), [installed evidence](AAROGEN_ANDROID_004_E2E_REPORT.md) and [APK](AAROGEN_ANDROID_004_APK_BUILD.md). All 17 requested reports are linked. The readiness note is historical.

- Final packaged test through --lab002 with AAROGEN_ANDROID004_EMULATOR=emulator-5556, AAROGEN_ANDROID004_INSTALLED=1 and PYTEST_ADDOPTS="-s -k chromium" passed 1 in 276.04s, 8 deselected, 4 warnings, exit 0. The actual installed app completed login, MFA, verified dashboard, patient list and logout. No test port mappings remain. All three debug startup waits timed out and subsequently displayed in 20.598 to 31.206 seconds. Investigate performance before hardware acceptance.
- Final Flutter suite after the timeline privacy test in apps/android/test/doctor004_test.dart passed 44, 2 live-only skips covered via --android002. Final flutter analyze --no-pub clean. The post-build change is test-only. No app runtime change followed packaging. The release remains blocked. No physical-device run.
- Nine APKs present. Current apps/android/build/verified/AAROGEN-ANDROID-004-debug.apk is 0.4.0+5, 213698802 bytes. Hash ec08c04cad6624e7b911deac48622d99ed18a0ac1006f565134a93982e7e35ce matched the installed base.apk again after logout. No migration beyond the existing SECURITY-001-FIX 0025. No production SOP, signing or deployment.
- Exact next proposed milestone is CLINICAL-004. First review the consultation lifecycle, immutable versions, amendment authority and prescription signing requirements with authorized clinical reviewers. Do not activate any clinical workflow based on this synthetic evidence. Do not restart earlier phases when resuming.

## CLINICAL-004 · 12 December 2026

Implemented Doctor consultation lifecycle, draft management, clinical versioning, digital prescriptions, server-side ReportLab PDF generation, Doctor Ed25519 signing keys, signature & minimal-data QR verification, and timezone-aware Doctor appointments (**Software implementation: VERIFIED WITH LIMITATIONS**; **Production release: BLOCKED**):
- **Backend & Database:** Added `backend/alembic/versions/0026_clinical_004.py` (`clinical_consultations`, `doctor_signing_keys`, `clinical_prescriptions`, `doctor_availability_slots`, `doctor_appointments`, `clinical_verify_rx_lookup`, `ENABLE` + `FORCE ROW LEVEL SECURITY`), `backend/app/models/clinical_004.py`, `backend/app/services/prescription_pdf.py`, and `backend/app/api/v1/clinical_004.py` (mounted in `router.py`). Verified `upgrade` -> `downgrade 0025` -> `upgrade` and `tests/test_clinical_004.py` (`1 passed`) on disposable PostgreSQL 18.4 including non-superuser `medconnect_app_user` RLS and concurrent double-booking prevention (`[201, 409]`).
- **Regressions:** `run_parity.py --auth004` (`177 passed, 32 skipped`, `1/1` diagnostic, `32/32` Nest parity), `--branch-review` (`6 passed`), `--lab002` (`9 passed`), `--vault002` (`98 passed`), `frontend-vite` (`typecheck`, `lint`, `build`, `65/65` Vitest), `frontend` Next.js (`tsc`, `lint`), `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (`46 passed, 2 skipped`), and `export_clean_source.py` (`1198` files, `4.72 MB`, `testzip()` PASS).
- **Android & Web Integration:** Extended `DoctorRepository`, `DoctorVault` (separate Ed25519 signing keypair), `DoctorWorkspace` / `ClinicalPanels`, `doctor_strings.dart`, `PatientRepository`, and `frontend-vite` (`endpoints.ts`, `DoctorAppointmentsPage.tsx`). Built & verified `apps/android/build/verified/AAROGEN-CLINICAL-004-debug.apk` (`com.aarogen.health`, `0.5.0+6`, `189,207,454` bytes, SHA-256 `e0f0a782226e292a44b251e9cec7d95c653562318c35b69e620a042972ea8144`). Emulator & physical-device acceptance remain `NOT EXECUTED`; licensed ICD catalog & clinical/legal governance remain `BLOCKED`. Next milestone: `ANDROID-005` (Native Laboratory App) or emulator/device acceptance of `AAROGEN-CLINICAL-004-debug.apk`. [Audit](AAROGEN_CLINICAL_004_AUDIT.md) · [Test Report](AAROGEN_CLINICAL_004_TEST_REPORT.md) · [APK](AAROGEN_CLINICAL_004_APK_BUILD.md)


### ANDROID-005 | Phase 0 | clinical audit and recovery | 12 December 2026

Shared main checkout with pre-existing uncommitted changes, no applicable AGENTS.md found. Confirmed com.aarogen.health 0.5.0+6 Android Debug v2, 189207454 bytes, SHA-256 e0f0a782226e292a44b251e9cec7d95c653562318c35b69e620a042972ea8144. The first install attempted before boot failed. The retry installed on AAROGEN_TEST_ONLY_API30, emulator-5556, hash matched and am cold start took 8360 ms. After waiting for Android's startup dialog, the original APK displayed App configuration is unavailable. Its live UI workflows remain BLOCKED on these exact bytes. The patient repository has CLINICAL-004 methods without working UI links. Vite has appointments and older append-only record forms. Prescriptions use server-decrypted storage encryption. Added a restricted clinical mode to backend-nest/test/run_parity.py. Initial test failed on nonexistent User.doctor_qualification. Removed only that obsolete fixture argument in backend/tests/test_clinical_004.py. AAROGEN_CLINICAL004_ONLY=1 with --lab002 passed 1 with 4 warnings, exit 0 in 6.93 s on disposable head 0026_clinical_004. Started regression batch. Next enforce active branch grants, MFA, D7 and workstation boundaries, implement native screens and retest with explicit debug origins. No production changes.


### ANDROID-005 | Phases 1-12 | implementation in progress

Added testing-only backend/app/booking/staff.py, per-session MFA in booking/app.py, branch-gated workspaces, admin operations, reauthentication, task-only pathologist view and scoped card resolution. Reused D7 five-minute password proof and work mandates plus existing workspace access function. Added Vite booking step-up UI and real test factor enrollment in lab002_acceptance.py and browser tests. Initial --lab002 -k android005 passed 1 selected (9 deselected) in 34.50s. AUTH-004 and branch regression batch exits 0. Android version 0.6.0+7 was unused. Added LabRepository, LabWorkspace, operations and clinical work panels under apps/android/lib/features/lab. No mobile clinical signing. Next finish localization, clinical document UI, run full regression and emulate. No new database schema or production mount.


### ANDROID-005 | Regression and live mobile acceptance in progress

LAB-002 10 passed including Chromium. AUTH-004 177 passed and 32 skipped, diagnostic 1 passed. Branch 6, VAULT-002 98, Android account 30 plus 2 live, Flutter 56 with two live skips, Vite 65. Both web type checks and lints and Vite build exited 0. First composite Android fixture failed the browser assertion for one booking after adding two staff reservations. The driver now identifies this fixture and asserts exactly one matching reference among three. Browser rerun passed. Next check the on-device stages before building the separate APK. No production connections or new migration.


### ANDROID-005 | On-device integration passed | APK build running

Flutter analyzer exited 0 after scoped fixes. CLINICAL-004 isolated regression exited 0. The live2 integration run passed the six role checks and exposed an early patient tap while the doctor list was loading. live3 waits for the patient row. It passed against migrated PostgreSQL, FastAPI, Vite Chromium and emulator-5556 with actual staff and doctor MFA, consultation finalization, prescription signing, appointment, patient prescription and laboratory PDFs, doctor decryption and revocation, and logout. The standalone debug build uses explicit local service origins. Next verify the binary and run installed staff acceptance, repeat Flutter tests, then finalize the archive and all 18 reports.


### ANDROID-005 | Phases 13-19 | APK installed and 18 reports present

0.6.0+7 com.aarogen.health, 214055200 bytes, SHA-256 845729b0b6ebf24a8dd9ef0e41dad594a58308c975b516aec449f390772f1c17. Debug v2 passed and installed hash matched. First launch wait timed out. ActivityTaskManager displayed the app after 17732 ms and the Sign in surface was confirmed. Next complete installed staff acceptance and rerun Flutter with the additional session-expiry and branch invoice checks. Initial ZIP exclusion, tracked file and CRC checks passed. Regenerate the final export after closure documentation.


### ANDROID-005 | Phases 0-19 | sandbox closure | 12 December 2026

See [A-Z closure](AAROGEN_ANDROID_005_CLOSURE.md), [test report](AAROGEN_ANDROID_005_TEST_REPORT.md), [API contracts](AAROGEN_ANDROID_005_API_MATRIX.md), [APK](AAROGEN_ANDROID_005_APK_BUILD.md) and [remaining work](AAROGEN_ANDROID_005_REMAINING_WORK.md). Staff screens, protected role routing, booking-to-report integration and the CLINICAL-004 recovery are complete within the documented limits. No schema change or production activation. LAB-002 at 0026 verified. Real Android integration and separate packaged acceptance passed. Installed SHA-256 matched before and after the UI test. Two slow launches were recorded. No test reverse mappings remained and the isolated AVD was stopped. Flutter analyzer clean and 58 passed with 2 service-dependent skips covered separately. An initial account-switch test used same-user revalidation and was corrected to perform two logins. Archive CRC, exclusion tests, source inventory and documentation links passed. Prior APKs intact.

Files added include backend/app/booking/staff.py, apps/android/lib/features/lab/{lab_repository,lab_workspace,operations,clinical_work}.dart, lib/app/lab_strings.dart, lib/features/patient/clinical_records.dart, integration_test/lab005_live.dart, test/lab005_test.dart and scripts/test_export_clean_source.py. Modified existing Android routing, auth role interpretation, scanner, doctor and patient screens, pubspec version, browser factor integration, LAB-002 factory and bench, clinical verification, acceptance drivers and source exporter. Preserve pre-existing local changes. All 18 ANDROID-005 documents plus closure, implementation tracker, phase status and remaining work are updated.

Stop after ANDROID-005. Next recommended work is CLINICAL-005 laboratory amendment governance under separate authorization. Keep mobile laboratory signing, clinical production, real infrastructure and Play distribution blocked. Physical acceptance was not executed.


### CLINICAL-005 | Phases 0-1 | 12 December 2026

Verified 0026 head and prior Android artifact. See CLINICAL_005_AUDIT and GOVERNANCE. Baseline regression running. Implement isolated append-only lineage, restricted staff review and notice projection next. No production activation.


### CLINICAL-005 | Phase 2 | 0027_clinical_005 added after 0026. Disposable upgrade, downgrade through 0020 and upgrade preserved the LAB-002 snapshot. New FORCE RLS append-only request history, notice and staff event tables. Patient and doctor projections limited to issued versions. Next exercise workflow and negative tests.


### CLINICAL-005 | Phases 3-8 | Test-only correction routes, authorized request, review, immutable draft revisions, QC trace revalidation, separate server-rendered signed V2 publication and family recall. Patient/doctor protected reads and capsule sharing consult lifecycle. Added clinical005_acceptance.py and dedicated parity runner switch. Initial migration check reached the previous staff suite before corrections.py existed, causing an import error. Full LAB-002 and dedicated tests running now. AUTH-004, branch, vault and Android account regressions exited 0. Next integrate authenticated Flutter, workstation and browser surfaces.


### CLINICAL-005 | Phases 9-11 | Version notices, protected retrieval, staff assignment signals, aggregate metrics, Vite review and Flutter clients implemented. TEST ONLY real browser amendment passed on disposable PostgreSQL including separate consent-bound capsule. No external delivery, no production activation. Native tests pending.


### CLINICAL-005 | Phases 12-13 | First restricted CLINICAL-005 suite passed 3 scenarios including concurrent release, rollback and recalls. Real Chromium amendment with separate Doctor capsule passed. Extended immutability tests pending rerun. Migration rehearsed. 60 Flutter tests passed, 2 opt-in cases executed separately. No production change.


### CLINICAL-005 | Phase 14 | AAROGEN_TEST_ONLY_API30 on emulator-5556 completed same-order V1 and V2 Patient and Doctor rendering, native technician request, workstation signing, rejection of wrong previous ID, consent revocation and cleanup. Live runner exit 0 in 333.08s. Extended CLINICAL-005 suite 3 passed including restricted-role write denials. No physical device.


### CLINICAL-005 | Phase 15 | LAB-002 rerun 10 passed. Vite build, typecheck, lint and 66 tests passed after restoring signed JSON compatibility. Next typecheck and lint passed. Flutter analyzer clean and 60 tests passed plus two separately run contract tests. Packaged login, MFA, branch and logout succeeded. Recipient event feed extension awaiting final database verification.


### CLINICAL-005 | Phase 16 | 12 December 2026

Final recipient feed tests passed, including wrong patient and post-revocation denial. APK debug 0.7.0+8 is 214086217 bytes. SHA-256 ED244BB7D1031DD43198D1A53DB8A6B94F491238523DC9F9B631BD9145DBFF98. The previous 005 APK hash was rechecked and unchanged. The export policy suite passed both exclusion tests. The final archive is verified separately after freezing the documentation.


### CLINICAL-005 | Phase 17 | 12 December 2026

Final unfiltered LAB-002 suite including Chromium amendment passed 10 tests after the feed changes. All 18 documents, the A-Z table and links were checked. See [closure](AAROGEN_CLINICAL_005_CLOSURE.md) and [test evidence](AAROGEN_CLINICAL_005_TEST_REPORT.md). Software, local security, sandbox and Android UI verified with limitations. Physical hardware not executed. Production blocked. Preserve prior APKs. Output pair under apps/android/build/verified is AAROGEN-CLINICAL-005-debug.apk and AAROGEN-CLINICAL-005-source.zip. Stop after CLINICAL-005. Recommended next engineering milestone ANDROID-006.


### ANDROID-006 | Phases 0-1 | Inspected checkpoint, clinical and security evidence, signed artifact history, service code, mobile and provider boundaries. Recorded ANDROID_006_AUDIT and NOTIFICATION_EVENT_MATRIX before implementation. Next add transactional producers, authorization and disposable migrations. No external delivery or production activation.


### ANDROID-006 | Phases 2, 3, 5, 6 | Added 0028 private events, scoped inbox, session-bound devices, leased outbox and source triggers. TEST ONLY runner, no production grants or external dispatch. CLINICAL-005 regression with inbox assertions passed. Checking delivery retries and device invalidation.


### ANDROID-006 | Phases 4, 7-11 | Added Flutter features/mobile, app/app_guard.dart, local strings, all role entry points, Kotlin MobileBridge, offline GET retry, preferences, version policy and support. 6 isolated backend cases passed including worker race and device cleanup. Added native patient report checks and packaged staff inbox test. Next run Flutter, LAB-002 and emulator.


### ANDROID-006 | Phases 12-14 | TEST ONLY LAB-002 all 10 including browsers passed. Branch, AUTH, VAULT, ANDROID-002, CLINICAL-004/-005, NestJS and web regressions passed. Flutter baseline 60 plus 10 mobile tests passed separately. Kotlin enrollment marker, settings channel and test formatting amended. Rechecking analyzer and combined Flutter. Running live emulator V1/V2 sequence.


### ANDROID-006 | Acceptance update | 8 ANDROID-006 tests and 3 CLINICAL-005 scenarios passed, including revoked queued SMS, lost lease, retry ceiling and opening stale history after withdrawal. Emulator confirmed real booking read-back, REPORT_RELEASED row, first page and filter. Corrected widget test synchronization by asserting the selected destination after navigation. Re-running full Android sequence and Flutter suite before packaging.


### ANDROID-006 | 13 December 2026 | resumed at phases 13-15

Recovered live3 evidence from 12 December, one Chromium plus native V1 and V2 acceptance passed in 208.33 s. All 8 notification and 3 recall/correction backend cases passed. Fixed native map decoding for version policy in app_guard.dart and mobile_settings.dart. Moved the locale-dependent settings call after the first frame. All 11 focused Flutter tests passed on rerun. Checking complete analyzer, Flutter suite and standard app APK. No provider activation or production release.


### ANDROID-006 | Phase 15 | 13 December 2026

Final flutter analyze passed, 71 Flutter tests passed with two separately verified live contracts. Normal Flutter debug APK built successfully with explicit emulator origins and Android Debug v2 certificate. com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. Unchanged prior 12 APKs present. Installed checksum matched on AAROGEN_TEST_ONLY_API30. First cold display 14544 ms exceeded am wait. Repeat COLD was 6752 ms, HOT 365 ms. Next confirm installed staff sequence, close the evidence record and verify source ZIP.


### ANDROID-006 | Phase 16 | 13 December 2026

ANDROID-006 | 13 December 2026 | VERIFIED WITH LIMITATIONS in the isolated development environment. com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 `B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D`. 71 Flutter, 8 notification and 3 CLINICAL-005 tests passed. The native Patient V1/V2 integration and installed staff smoke passed. External delivery and production BLOCKED. Physical acceptance NOT EXECUTED. See AAROGEN_ANDROID_006_CLOSURE.md.

Exit 0 on 13 December 2026. One packaged Chromium-selected acceptance case passed in 160.71 seconds with nine unrelated cases deselected. ADB verified the installed SHA-256 before access. The normal APK reached real isolated FastAPI through loopback ports 8000 and 8001. Staff sign-in, MFA, branch selection, booking desk, scan control, authorized inbox, preferences, the installed 0.8.0 +9 label, current server policy and logout to sign-in passed. The harness has separate checks for the V1 and V2 integration build. No real provider, camera hardware or biometric sensor was exercised by this packaged smoke test.

Updated all 17 requested documents. The verified directory holds the APK and is the target for the clean source ZIP and SHA-256 sidecars. Validate CRC, filtered archive content and document/source matches before handoff. Next recommended work is ANDROID-007 only after review of the outstanding blockers. No live provider, release or clinical activation.


### ANDROID-006 | Source and acceptance verification complete | 13 December 2026

Packaged staff login, MFA, branch desk, inbox, native version, server policy and logout passed. WARM 3192 ms with the same process. Isolated AVD stopped after tunnel cleanup. Source export passed CRC, all 17 required documents, 604 eligible tracked source paths, 1285 entries total and zero forbidden path or signature matches. The archive and APK are under apps/android/build/verified with separate SHA-256 files. No production activation. Stop at ANDROID-006.


### ANDROID-007 | 13 December 2026 | Phases 0 and 1

Started from ANDROID-006. 247 pre-existing Git changes preserved, no applicable AGENTS.md. CLI inspected all 13 prior versions. Build 10 unused. 0028_android_006 is latest. Baseline APK SHA-256 B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D matched after install. No physical device via adb devices -l. python scripts/android007_measure.py 006 exit 0 on TEST ONLY API30 x86_64, 1080x1920, guest 2028600 KB. Cold ms 7020/5830/3194, warm 6970/4108/2140, enabled Sign in polling upper bounds 11783/8219/5642. Sampled PSS max 367064 KB. Instrumented doctor004_test.dart, lab005_live.dart and lab002_browser.py for screen and request probes. Next measure the isolated native and Chromium workflow, optimize and regress. Local execution logs use apps/android/.dart_tool/a007-*.log and stay excluded.


### ANDROID-007 | Phases 2-9 | Implemented guarded startup and signer verification, new badge count path, parallel dashboard reads, smaller logo decodes, opt-in compact debug packaging, private PDF lifecycle invalidation, API 30+ memory-backed renderer, and private-symbol exclusions. Added restricted-role query and TLS/Flutter tests. No migration. Next run analyzer and native tests. Backend suites running from the parity harness. Online npm audit and pip scanner acquisition rejected by automatic review because of external dependency metadata. No retries to external scanner services.


### ANDROID-007 | Phases 10-13 | scripts/android007_apk_review.py on 006 exit 0, aapt min 24, no flagged signature, Dart lock inventory 86 components. scripts/test_export_clean_source.py passed 2/2. flutter analyze --no-pub now clean after adding braces. First unit run 76 passed, 2 skipped, 1 failed on cryptography Encoding.name. Explicit suffix fix, targeted flutter test --no-pub test/android007_tls_test.dart passed, full rerun started. python -u backend-nest/test/run_parity.py --auth004 passed 177, 32 skips for separate schema runs, diagnostic 1 and Nest 32. --branch-review 6, --android002 30 and 2 live Dart tests, --lab002 with AAROGEN_CLINICAL004_ONLY=1 passed 1, AAROGEN_CLINICAL005_ONLY=1 passed 3, AAROGEN_ANDROID006_ONLY=1 passed 9 after fixing fixture modulo. FORCE RLS 512 rows median page 21.638 ms vs count 3.288 ms. Baseline native harness captured timings through V1 for 8 roles. Browser timed out publishing V2, so no V2 baseline claimed. Extended only Playwright response wait. New changes in frontend/e2e/lab002-browser.mjs and backend/tests/android004_apk.py. Next confirm full LAB, VAULT, unit rerun and optimized live V1/V2, then build verified APK. Physical acceptance NOT EXECUTED. Evidence logs apps/android/.dart_tool/a007-*.log are excluded from source.


### ANDROID-007 | Phase 13 | VAULT-002 98 and catalog comparison passed. Vite npm.cmd run typecheck, lint, build and test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000 passed 66 tests, chunk warning >500 kB. Next npx.cmd --no-install tsc --noEmit and npm.cmd run lint passed. flutter test --no-pub --concurrency=1 --reporter expanded passed 77 with 2 live skips, both covered by ANDROID-002. First optimized live run hit Gradle Base64 qualification. Fixed import in android/app/build.gradle.kts. Second build and install succeeded. AppGuard now covers delayed foreground verification and two further widget cases are queued. Next check live2, patient, packaged APK, updated unit suite and release packaging. No production activation.


### ANDROID-007 | Phase 13 live2 passed | Single chromium case plus Android native flow 1 passed, 9 deselected in 408.72 s. All eight workspace probes passed, 243 HTTP sends for the entire scenario, first patient dashboard 579 ms, inbox 940 ms, authorized list 48 ms, verified PDF 2573 ms. V1 digest/signature/ciphertext unchanged through workstation V2, correction read-back, revocation and logouts passed. Final Flutter analyzer clean and flutter test --no-pub --concurrency=1 --reporter expanded 79 passed, 2 separately covered live skips. Camera USER_FIXED prevented initial --android003-fix. Restored Ask every time in AAROGEN_TEST_ONLY_API30 settings only. Next check patient2 then the explicit debug package with build, verify and installed logs. See AAROGEN_ANDROID_007_UI_ACCEPTANCE.md.


### ANDROID-007 | Phase 13 patient2 passed | AAROGEN_ANDROID003_FIX_EMULATOR=emulator-5556 python -u backend-nest/test/run_parity.py --android003-fix. All-scope native picker, PHR upload/download and owner denial, consent, expired session, actual camera prompt denial, encrypted backup, browser interoperability and second-launch import. Both Flutter tests and outer 1 passed in 315.34 s. Phase 14 regular entry point build queued with AAROGEN_COMPACT_DEBUG=1, AAROGEN_ENV=emulator and explicit 127.0.0.1 ports 8000/8001/8002. See a007-build, a007-verify and a007-installed logs under the local Android .dart_tool directory.


### ANDROID-007 | Phase 14 APK | apps/android/build/verified/AAROGEN-ANDROID-007-debug.apk com.aarogen.health 0.9.0+10, 176328465 bytes, SHA-256 2C89B0C7A7EA56837B150BA4A9528BB874624E97D011976536AB9AE19BA24657. Debug v2 signature passed and emulator base hash matched. Offline archive scan exit 0. Original 214216197 bytes. Of the reduction, 15675418 bytes are stored ZIP entries and 22212314 are archive layout overhead. First 007 cold sample lacked TotalTime, hot outlier 9104 ms, sampled PSS max 443703 KiB. Keep the first series. Next check installed smoke and repeat the three launch samples to fill the missing observation. Release check still open.


### ANDROID-007 | Phase 14 installed exit 0 | One outer chromium case passed, 9 deselected, 152 s. Verified packaged checksum, synthetic login, receptionist MFA, branch, inbox, build policy, virtual camera permission with two open/close cycles (3156 and 4887 ms upper bounds), three XML marker scans before and after logout. Active camera client marker only at second sample, no optical scan claim. See TEST_REPORT and UI_ACCEPTANCE. Phase 15 repeat launch series in progress. Next test isolated release packaging, finish comparison and clean ZIP.


### ANDROID-007 | Phase 15 important correction | ADB events contained three am_anr FocusEvent timeouts in two 007 launch series, zero am_crash. Earlier script missed am_anr, invalidating its zero count. Corrected scripts/android007_measure.py to scope timestamp and package and fail on stability events. python scripts/test_android007_measure.py passed. Valid cold samples median 5321 ms vs 5830, missing 3 of 6. Warm 6487 vs 4108 ms, peak sampled PSS 489296 vs 367064 KiB. No startup improvement claim. Camera cleanup independently confirmed two connects, two disconnects, denied permission, no ADB reverse tunnels left. Closed dedicated AVD for release check. Next retest startup after a clean AVD boot and keep any failures in the report. Production remains blocked.


### ANDROID-007 | Phase 14 release packaging | Regenerated the plugin registrant with normal flutter build (no --no-pub) and narrowed only the optional Play loader keep rule in proguard-rules.pro. Split APK and AAB commands in RELEASE_BUILD passed. Android Debug test identity for unconfigured packaging only. arm64 27057811 bytes, armv7 23107847, x64 29351573. AAB 64033798 bytes com.aarogen.health 0.9.0+10. Final compiled manifest, XML resource ID resolution, DWARF section and signature checks passed. Private outputs apps/android/build/verified/ANDROID-007-test-only/. Approved HTTPS and configured release runtime acceptance still blocked. Next review fresh launch logs, restore dev plugin metadata, verify archive.


### ANDROID-007 | Phase 15-16 | Fresh boot with AAROGEN_TEST_ONLY_API30. python -u scripts/android007_measure.py 007 exit 0, three process starts, no am_anr or am_crash in the fresh buffer. Cold median 3464, warm 3206, hot 313, upper bound 6370 ms, peak sampled PSS 437546 KiB. Earlier three ANRs remain unresolved. Closed only that AVD. flutter pub get --offline --enforce-lockfile restored development registration, lock unchanged. Twenty reports in documentation/AAROGEN_ANDROID_007_*.md. Scope PARTIAL, external providers and production BLOCKED. Source export command python scripts/export_clean_source.py --out apps/android/build/verified/AAROGEN-ANDROID-007-source.zip. Verify CRC, archived content, signature exclusions and SHA-256 sidecars. Next engineering task is a controlled focus-event and memory trace on approved devices. DESKTOP-001 is recommended separately. Do not start it as part of this milestone.


### ANDROID-007 | Phase 16 final receipt | Exit 0. Source ZIP 5160888 bytes, SHA-256 3302BFD1553B9B982487CDA724F42440095D6507C00E45F71B984ADBA3D184FB. 1311 entries. CRC, path and key-signature checks passed. 87 required entries compared including migration files, lockfiles, changed sources, checkpoint before receipt and all 20 reports. Both .sha256 sidecars cross-checked. Previous 006 SHA-256 unchanged and all 13 older APKs preserved. Export security 2 passed, event counter 1 passed and git diff --check on affected files exit 0. This receipt follows archive creation. Do not repeat completed packaging. Investigate focus ANRs and memory first. See AAROGEN_ANDROID_007_CLOSURE.md. No deployment.


### 13 Dec 2026 | ANDROID-007-FIX A1-A2 | Handover verified. 78 modified and 195 untracked entries before changes. No AGENTS.md found. apksigner 36.0.0 v2 and SHA-256 match debug and all 3 release APKs. JAR verification and source ZIP CRC matched. python -m alembic heads = 0028_android_006. No physical device. On AAROGEN_TEST_ONLY_API30 retained Android diagnostics yielded 3 historical data_app_anr FocusEvent traces, MainActivity Flutter native frames, guest CPU 94/98/94%, no unique blocking call. Kept raw content off disk. scripts/android007_stability.py --runs 20 checks installed build 10 SHA-256, 20 cold/warm/hot trials in progress. No Android app change justified yet. Next full regression and repeated report workflow. Keep production blocked.


### 13 Dec 2026 | ANDROID-007-FIX A3-A7 and prerequisites | Trial 6 reproduced a 5263 ms focus timeout at 100% guest CPU, no usable main stack in its trace. Trial 14 also recorded an ANR. Do not claim restart resolved it. Added scripts/android007_anr_history.py, android007_recreate.py and repeated PDF probes in integration_test/lab005_live.dart. Local Ruff 0.15.1 S scan flagged 8 for review. APK compiled checks and signature checks passed. User approved official prerequisites. Pre-download storage audit C free 54127923200, D free 158850584576 bytes. WebView2 158.0.4370.61 present. Started WinGet Microsoft.VisualStudio.2022.BuildTools VCTools only and Rustlang.Rustup minimal before new preference for D. Estimate 4-8 GB download, 15-25 GB incl builds. Current process is non-admin. Await OS installation outcome, reserve D for dependencies and outputs. No apps/desktop at intake. No protected originals or user databases touched.


### 13 Dec 2026 | ANDROID-007-FIX PARTIAL | See FIX_CLOSURE and STABILITY_TEST_REPORT. 3 ANRs in 17 trials, separate control 0/6, no release APK change. Flutter format/analyze/unit exit 0. Regression logs apps/android/.dart_tool/fix-*.log running. DESKTOP-001 next. No Tauri app found. WinGet verified Microsoft and Rustup bootstrapper hashes. Only MS C++ and SDK approved for admin. No production activation.


### 13 Dec 2026 | DESKTOP-001 foundation | apps/desktop React + Rust manifests, src-tauri/src/{lib,api,security,commands}.rs and allow-dispatch/allow-lock only. Windows user DPAPI session-only refresh. Branch and MFA recheck. Waiting for WinGet, npm and cargo build --features custom-protocol. Next UI and actual native verification. scripts/test_export_clean_source.py 3 passed. ANDROID live --lab002 1 passed 9 deselected all 8 roles plus three viewer cycles, 250 requests. AUTH --auth004 177 passed 32 skipped, separate diagnostic and parity passed. bk logs under apps/android/.dart_tool.


### 13 Dec 2026 | DESKTOP-001 React and permissions | apps/desktop/src, src-tauri, icons, tests. npm install --ignore-scripts --no-audit --no-fund using D cache. Tauri CLI 2.13.1. Initial TS form type error fixed, npm run build exit 0, npm test 4 passed. python backend-nest/test/run_parity.py --lab002 with AAROGEN_DESKTOP001_ONLY=1 PYTEST_ADDOPTS="-k contracts" exit 0 with 1 passed and native test deselected. backend/tests/desktop001_acceptance.py and frontend/e2e/desktop001.mjs next need Windows binary. Microsoft SDK installation running. Android repeat exit 1 additional ANR in 6 trials, total 4 in 23 trials. See STABILITY_TEST_REPORT. No release claim.


### 13 Dec 2026 | DESKTOP-001 setup | Microsoft.VisualStudio.2022.BuildTools WinGet exit 0 at 16:07. vswhere 17.14.37930.15, VC Tools 14.44.35207, cl 14.44.35230.0, Windows Kits 10.0.26100.0 x64 kernel32, UCRT and rc present. Rustup started. Vite 66 passed, Next typecheck and lint passed. See DESKTOP_001_TEST_REPORT and companion architecture docs. Browser synthetic check passed. Next run Rust tests, Tauri NSIS and native tests. No clinical activation.


### 13 Dec 2026 | Windows native build | cargo build --features custom-protocol succeeded using D:/AarogenDev/desktop-target, Rust 1.100.1. Initial TEST ONLY executable C1385FAB69433D9514233F294FAD03035016C77D86EA79BA1AC2DD28194ED6B3 is superseded. DO NOT DISTRIBUTE. DPAPI account mismatch denied but mutation at offset 4 was accepted in first Rust test (4 pass 1 fail). Added ephemeral HMAC covering whole ciphertext in security.rs and full byte mutation loop, rerunning cargo test --offline --features custom-protocol. First overlapping Tauri build saw stale dependency snapshot before ring change, rerunning npm run tauri -- build --debug --bundles nsis. Original synthetic E2E probe is diagnostic only. See fix-rtest2, fix-native, fix-e2e in apps/android/.dart_tool. Next verify final exact binary, install/uninstall, update docs and export source.


### 13 Dec 2026 | DESKTOP-001 Windows acceptance | Native cargo test rerun 5 passed, Clippy -D warnings passed. NSIS 3.13 build exit 0. apps/desktop/build/verified/AAROGEN-DESKTOP-001.exe C74A1649619ACDD446562A97E105F699807C8644B2811C62010D071F679FCD41 and AAROGEN-DESKTOP-001-setup.exe 25B144737F78D7C05D9105204082F28457B30C7498B41BDBC306484B52E139EA. Per-user install exited 0. Header comparison verified exactly one expected UNK to NSS Tauri bundle marker change. Installed SHA 6CC5C28D613D8B5283C352131B6F2587B37ADA74B82370467DA783DE8E9951B3. Initial superseded run hit locked temp WebView file during cleanup, added WM_CLOSE and bounded child wait. Installed native E2E exit 0 including all 6 staff roles and revocation. Next standalone TOTP check, uninstall only D:/AarogenDev/install-test-001 then export. Test only.


### 13 Dec 2026 | Closure | ANDROID-007-FIX PARTIAL. DESKTOP-001 VERIFIED WITH LIMITATIONS for test-only foundation. See AAROGEN_DESKTOP_001_CLOSURE.md, E2E_REPORT, INSTALLER_BUILD and TEST_REPORT. Installed and standalone synthetic native tests returned 0, 1 passed each in 69.76 s and 100.44 s. Standalone TOTP accepted. Verified uninstall exit 0, test registration and directory absent. Both project artifacts preserved. No clinical or production activation. Final source export follows. Exact next development action after handover is to profile retained focus ANRs on an idle authorized Android environment and expand populated desktop fixtures under recommended DESKTOP-002. No later milestone started.


### 13 Dec 2026 | Source export receipt | python scripts/test_export_clean_source.py 3 passed. python scripts/export_clean_source.py --out ../AAROGEN-ANDROID-007-FIX-DESKTOP-001-source-20261213.zip exit 0. 6133580 bytes, SHA-256 E66E04A902A46AD5262A2BB5BAAAF46CF65BEB9C393F72616E2E7E64B66DBCF8. Two CRC checks, exclusions, 1364 entries including 26 desktop files, branding, both lockfiles, fixtures and 0028 migration verified. Receipt appended after archiving to avoid self-reference. Final statuses and next actions unchanged.

### 13 Dec 2026 | ANDROID-007-FIX-02 + DESKTOP-002 | Closure
- **ANDROID-007-FIX-02 (`0.9.2+11`):** Remediated focus-dispatch ANR root causes (duplicate raster threads / engine overlap on `FLAG_ACTIVITY_CLEAR_TASK`, synchronous integrity I/O on UI thread, frame-0 `session.restore()` race) in `MainActivity.kt` (`FlutterEngineCache`, `integrityExecutor`) and `lib/app/app.dart`. `flutter analyze --no-pub` clean (`0` issues), `flutter test --no-pub --concurrency=1` passed `79` (`2` live skips). Built `apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk` (`189,375,318` bytes, SHA-256 `c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c`, `apksigner` v2 `Verifies`). Across **30** forced-start stability trials (`10 + 20`) on `AAROGEN_TEST_ONLY_API30` (`emulator-5556`), recorded **0 ANRs**, **0 crashes**, **0 driver errors**, warm median `984.5`/`1104.0 ms` (down from `9016 ms`), hot median `258.0`/`412.0 ms`, peak PSS `336,315 KiB`. Physical-device acceptance `NOT EXECUTED`. [Closure](AAROGEN_ANDROID_007_FIX_02_CLOSURE.md)
- **DESKTOP-002 (`0.2.0`):** Extended `apps/desktop/` Rust IPC (`commands.rs`: Reception check-in/invoice/payment/cancel, Branch Admin unpaid-only invoice void, Phlebotomist collection/address, Technician sample receipt/result entry/review/QC, Owner/Admin/Tech inventory, Pathologist CLINICAL-005 correction request/list, `WorkstationStatus` enforcing `native_signing_allowed: false`, and `PrintAllowlist`) and React UI (`main.tsx`, `localization.ts`). `cargo test --offline --features custom-protocol` (`6 passed`), `cargo clippy --offline --features custom-protocol -- -D warnings` (Exit `0`), `npm run build` (`1586` modules), `npm test` (`5 passed`), `--branch-review` (`6 passed`), `--lab002 -k contracts` (`1 passed`), `test_export_clean_source.py` (`3 passed`), `export_clean_source.py` (`1364` entries, `5.85 MB`, `testzip()` PASS). Built & verified `apps/desktop/build/verified/AAROGEN-DESKTOP-002.exe` (`17,606,144` bytes, SHA-256 `11D34C77CAF1B52FED63F8C9349967360A4E2BCC88614EDF3EAD3780943817D9`) and `AAROGEN-DESKTOP-002-setup.exe` (`4,309,341` bytes, SHA-256 `5479B250957578C64DAEBE4D150AD4016BE38B51778C4341AB976FC4866BF82B`), plus silent per-user install/uninstall rehearsal. Production release remains **BLOCKED**. Next milestone: **GATEWAY-002**. [Closure](AAROGEN_DESKTOP_002_CLOSURE.md)


### 13 Dec 2026 | DESKTOP-002-FIX + GATEWAY-002 audit. Verified supplied sizes and SHA-256 for Android FIX-02 and both Windows 002 files with Get-FileHash. Alembic heads 0028_android_006. 78 modified and 227 untracked at handover. No applicable AGENTS.md. DESKTOP_002_CLOSURE present, no standalone 002 E2E, TEST or REMAINING_WORK reports. Next full lab runner with no -k or *_ONLY, then CLINICAL-004/005, native UI, Android measurement. Synthetic tests only. Logs apps/android/.dart_tool/g2-*.log.


### 13 Dec 2026 | Part A | LAB-002 unfiltered 10 passed with AAROGEN_CLINICAL005_BROWSER=1 python -u backend-nest/test/run_parity.py --lab002. Android measurement driver separates each am timing from UI readiness. python scripts/test_android007_measure.py 3 passed. Next API 30 FIX-02 3-trial probe. Native audit identified missing /bench paths and incorrect check-in, void, correction and print logic. No new clinical endpoint planned for Part A.


### 13 Dec 2026 | CLINICAL-004 1 passed, CLINICAL-005 3 passed. Initial startup probe exit 1 (one RuntimeError, no ANR), preserve g2-probe. Manual COLD/WARM/HOT confirmed. Retain am_status and separate UNKNOWN timing instead of losing a full readiness trial. Next python -u scripts/android007_stability.py --apk apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk --sha256 c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c --runs 10. Version 0.2.1 fixes branch-scoped operations. Next installed synthetic UI.


### 13 Dec 2026 | DESKTOP-002-FIX | Operational form and native IPC corrections in apps/desktop src/main.tsx, operations.tsx and src-tauri/src/commands.rs. TEST ONLY UI bridge in backend/tests/{desktop001_acceptance,lab002_acceptance,lab002_browser}.py and frontend/e2e/{desktop002,lab002-browser}.mjs. LAB-002 10, CLINICAL-004 1 and CLINICAL-005 3 passed without a contract filter, exit 0. No database changes. npm.cmd run tauri -- build --debug --bundles nsis -- --offline failed TS17015 then exit 0 after JSX fix. Installed NSIS 0.2.1 to D:/AarogenDev/install-fix002, exit 0, 17657344-byte installed PE matches after the 3 NSIS marker bytes. Android measurement scripts now separate am timeout, missing timing and readiness, verified FIX-02 unchanged. Next run AAROGEN_DESKTOP002_LIVE=1 AAROGEN_CLINICAL005_BROWSER=1 AAROGEN_DESKTOP_TEST_EXE=<installed>/aarogen-desktop.exe PYTEST_ADDOPTS='-s -k chromium' python -u backend-nest/test/run_parity.py --lab002 against disposable PG. Do not promote artifacts until UI passes. Hardware and production blocked.


### 13 Dec 2026 | Android measurement | python scripts/test_android007_measure.py plus python -u scripts/android007_stability.py --apk apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk --sha256 c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c --runs 10 on the dedicated API 30 AVD. 10 runs exit 2. am reported timeout/UNKNOWN for cold trials 6, 9 and 10. No substitution. Historical exit 1 preserved. Device stopped. Windows native acceptance running (g2-fixui.log). Gateway audit found existing demo raw SQLite and unauthenticated local spool files unsuitable for this new path. Added TEST ONLY lab-gateway/aarogen_gateway/{protocol,simulator}.py with two bounded fixture profiles. Next implement machine-scoped enrollment and protected queue. Hardware blocked.


### 13 Dec 2026 | Desktop 0.2.1 | Installed native first run exit 1 due to missing D7 password verification on branch void. Added password confirmation and rebuilt, uninstalled initial candidate. Second run verified owner, admin void, receptionist, phlebotomist and technician via UI including duplicate rejection. Exit 1 on Pathologist clinical detail expectation, which requires workstation. Corrected test to assert metadata in review-tasks and denial of cases and correction details. Next repeat native test. 0029_gateway_002 added with six FORCE RLS tables, 0028 to head and back via disposable parity. New backend/app/booking/gateway.py and lab-gateway/aarogen_gateway/delivery.py ready for tests with AAROGEN_GATEWAY002_ONLY=1 python -u backend-nest/test/run_parity.py --lab002. No production changes.


### 13 Dec 2026 | Gateway registration, staging and delivery | python -u backend-nest/test/run_parity.py --lab002 with AAROGEN_GATEWAY002_ONLY=1 passed 1, exit 0, downgrade 0029 to 0028 and re-upgrade succeeded on disposable database. Exercised concurrent idempotency, signed ingest, mapping approval, role denial, quarantine, refusal of review without QC, rotation and expiry. Added virtual_print.py and explicit printer/job checks plus queue tests. Next repeat including print workflow, local queue, auth and branch regressions. No physical operations.


### 13 Dec 2026 | DESKTOP-002-FIX | Installed UI operations and changes stages and browser V2 immutable V1, patient decryption and Doctor revocation reached success. D7 fix retained. apps/desktop/build/verified TEST ONLY

AAROGEN-DESKTOP-002-FIX.exe 17661952 0.2.1 8664 NotSigned C65CE5D27248800BB17D9C17D6D07BC1538640908E1CBC4DD80C41DBBBD16990
AAROGEN-DESKTOP-002-FIX-setup.exe 4323469 0.2.1 014C NotSigned B5B98C62A6A0231B7D08221EBD46B8A4172C0C58B38AB334B1B68F6CCBE893F0

Queue 5 passed with unique --basetemp after default directory denied. GATEWAY002_ONLY 2 passed after print addition. Next compile 0.3.0 with npm.cmd run tauri -- build --debug --bundles nsis -- --offline, Windows native dashboard acceptance, isolated Android/Chromium workflow, final regressions. Auth, Branch, Android002, Vault, Android006 running in g2-core.log.


### 13 Dec 2026 | Gateway desktop | fixed installed 0.2.1 acceptance ended exit 0 (1 passed, 9 deselected, distinct from unfiltered suite). Uninstall 0, key and directory absent. Tauri 0.3.0 build exit 0, per-user install D:/AarogenDev/install-g2 exit 0 and exact NSIS marker match. Unsigned TEST ONLY candidates in apps/desktop/build/verified

AAROGEN-GATEWAY-002-DESKTOP.exe 17774592 0.3.0 8664 NotSigned 02A6FEAC3ADF45C257B317ACCD89F1932C990231759B484ED4C987DA913FE2C0
AAROGEN-GATEWAY-002-DESKTOP-setup.exe 4344788 0.3.0 014C NotSigned 9C92082086FE0646563995F105E97C054F7785E96EDF3CC2C96B81D5B1AB88D4

Current AAROGEN_GATEWAY002_LIVE=1 AAROGEN_CLINICAL005_BROWSER=1 AAROGEN_DESKTOP_TEST_EXE=D:/AarogenDev/install-g2/aarogen-desktop.exe PYTEST_ADDOPTS='-s -k chromium' python -u backend-nest/test/run_parity.py --lab002. Added Windows DPAPI identity adapter and test, Python simulator packager, Android startup widget tests. Next rerun isolated queue tests, desktop cargo and web regressions.


### 13 Dec 2026 | GATEWAY-002 tests | Six local tests including DPAPI, crash recovery and invalid ACK, three export tests, Ruff S and package smoke checks all exit 0. Python zipapp ../AAROGEN-GATEWAY-002-TEST-ONLY.pyz (17200 bytes) SHA-256 42f4d78c7df959f087a86fe868afad8b887582b5ca2fca93c4c6dca4c6976e81. Installed 0.3.0 reached UI virtual jobs. Start sequential desktop, Vite, Next.js, Rust and Flutter regressions. Logs g2-suite.log under apps/android/.dart_tool. Commands preserved below.

```powershell
Set-Location apps/desktop
npm.cmd test
# return to repository root
Set-Location apps/desktop
npm.cmd run build
# return to repository root
node frontend/e2e/desktop001-ui.mjs
# return to repository root
Set-Location frontend-vite
npm.cmd run typecheck
# return to repository root
Set-Location frontend-vite
npm.cmd run lint
# return to repository root
Set-Location frontend-vite
npm.cmd run build
# return to repository root
Set-Location frontend-vite
npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000
# return to repository root
Set-Location frontend
npx.cmd --no-install tsc --noEmit
# return to repository root
Set-Location frontend
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd run lint
# return to repository root
Set-Location apps/desktop/src-tauri
cargo.exe test --locked --offline --features custom-protocol
# return to repository root
Set-Location apps/desktop/src-tauri
cargo.exe clippy --locked --offline --features custom-protocol --all-targets -- -D warnings
# return to repository root
Set-Location apps/android
flutter.bat analyze --no-pub
# return to repository root
Set-Location apps/android
flutter.bat test --no-pub --concurrency=1 --reporter expanded
```


### 13 Dec 2026 | Native 0.3.0 and Chromium | g2-ui1 exit 0 (1 passed, 9 deselected, 247.16 s). Verified signed network delivery with real sandbox HTTP, duplicate and unknown barcode, Technician assigned worklist, manual staging, review, workstation V1 and V2, stale virtual V1 job rejection, patient browser PDF and doctor capsule with consent. Separate emulator acceptance remains. AUTH-004 177 passed 32 skipped, independent diagnostic 1 and Nest 32 passed, exit 0. Next use isolated databases to rerun security head, gateway and complete unfiltered LAB-002 + CLINICAL-004 and 005 at new migration head. Runs queued after g2-core.log.

```powershell
$env:PYTEST_ADDOPTS='-rs'
$env:AAROGEN_SECURITY001_ONLY='1'
python -u backend-nest/test/run_parity.py --lab002
$env:AAROGEN_SECURITY001_ONLY='0'
$env:AAROGEN_GATEWAY002_ONLY='1'
$env:PYTHONUNBUFFERED='1'
python -u backend-nest/test/run_parity.py --lab002
$env:AAROGEN_GATEWAY002_ONLY='0'
$env:AAROGEN_CLINICAL004_ONLY='1'
python -u backend-nest/test/run_parity.py --lab002
$env:AAROGEN_CLINICAL004_ONLY='0'
$env:AAROGEN_CLINICAL005_ONLY='1'
python -u backend-nest/test/run_parity.py --lab002
$env:AAROGEN_CLINICAL005_ONLY='0'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```


### 13 Dec 2026 | Resume | Flutter analyze exit 0, flutter test 81 passed and two live-only skips. Vite 66, desktop 5, Rust 7, security head 8, gateway head 2, clinical head 1 and 3 including held and withdrawn print denial. All exit 0. Prior g2-ui1 installed 0.3.0 passed. Next python -u scripts/android007_recreate.py on AAROGEN_TEST_ONLY_API30 and installed EXE with the opt-in Flutter and Chromium fixture. Preserve the checksum-verified FIX-02 APK and restore after the temporary Flutter test.

```powershell
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:PYTHONUNBUFFERED='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\install-g2\aarogen-desktop.exe'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```


### 13 Dec 2026 | GATEWAY-002 | Full applicable LAB-002 at 0029 passed 10, 4 warnings, exit 0. Updated Android stability report, six reattachments passed, exit 0. Both live Flutter cases ran in ANDROID-002. 413 registry crates and 113 JS package sources checked offline, 9 Python packages matched the test lock. Current g2-androidLive.log follows installed Windows and Android acceptance. Next finish the run, verify receipt and V2 outcomes, restore FIX-02 and check the clean ZIP. No external scanner or physical test was started.


### 13 Dec 2026 | Combined mobile retry | First PowerShell wrapper parse failure before starting any fixture. g2-androidLive exited 1 after gateway and Technician review, timed out selecting the transient desktop logout menu. Updated frontend/e2e/desktop002.mjs to use the same sign-out control on the installed Settings page. Keep the authentication and post-logout denial assertions. Next g2-androidLive2.log with unchanged combined flags and TEST ONLY AVD.


### 13 Dec 2026 | GATEWAY-002 | Combined g2-androidLive2.log passed in 535.98 s, 1 passed, 9 deselected, 4 warnings, exit 0. Installed 0.3.0 + Chromium + Android API 30 using disposable PostgreSQL at 0029. Technician staged review, V1/V2 signature, recipient access and revocation checks passed. PostgreSQL stopped. No reverse tunnel remained. Reinstalled checked FIX-02 on test AVD, confirmed installed hash c6addf635d09e15ef0602e36355eaca78be6b3fbf6a22881cb87cd1c8e577f1c and stopped the AVD. Test uninstall of install-g2 exited 0, HKCU entry and installation directory absent. Next finish E2E, build, closure documents and verify source ZIP. Production remains blocked.


### 13 Dec 2026 | GATEWAY-002 | Completed 21 GATEWAY-002 reports, two DESKTOP-002-FIX reports and Android measurement update. Local path and link check passed for all 24. Scoped git diff --check exit 0. Full acceptance matrix, exact command history, blockers and checksums in documentation/AAROGEN_GATEWAY_002_CLOSURE.md and linked reports. No further API or migration changes. Next run python scripts/export_clean_source.py --out ../AAROGEN-GATEWAY-002-source.zip then python scripts/check_gateway002_export.py ../AAROGEN-GATEWAY-002-source.zip. Store final digest outside the archive. Stop after GATEWAY-002. BACKEND-INTEGRATION recommendation only.


### 13 Dec 2026 | GATEWAY-002 | STOPPED AT REQUESTED MILESTONE

Source packaging and verification commands above exited 0. ../AAROGEN-GATEWAY-002-source.zip has 1406 entries, 6222770 bytes, SHA-256 6f41de5fdf3f785b233304754da361e8c5c6eaff321c39fbf6246e979638e4db. CRC, allowed names, duplicate, required source, branding and common secret-pattern checks passed. All 21 archived GATEWAY-002 documents matched disk. This final checksum record is intentionally outside the archive.

../AAROGEN-GATEWAY-002-SHA256SUMS.txt contains nine independently rechecked SHA-256 values relative to the Abhi folder, including ../AAROGEN-GATEWAY-002-TEST-ONLY.pyz and the preserved Android FIX-02 APK. Current Windows 0.3.0 files under apps/desktop/build/verified/ are AAROGEN-GATEWAY-002-DESKTOP.exe and AAROGEN-GATEWAY-002-DESKTOP-setup.exe. Both unsigned TEST ONLY. Full Windows 0.2.1 and 0.3.0 sizes and SHA-256 in AAROGEN_GATEWAY_002_BUILD_REPORT.md.

See AAROGEN_GATEWAY_002_CLOSURE.md for the ten verdicts and A-Z handover. Combined run exited 0. Android timing exit 2 retains three missing metrics. No live hardware acceptance, production scans, service activation, clinical defaults or production migration. Physical analyzer and production BLOCKED. No pending test installation. BACKEND-INTEGRATION recommended as the next separately scoped major software milestone, not started.


### 13 Dec 2026 | BACKEND-INTEGRATION-001 | Completed unified staging architecture, `/api/v1/ready` + `check_redis_health()`, sanitized `X-Request-ID` correlation, `infrastructure/docker/docker-compose.staging.yml` + `nginx.staging.conf`, and `backend/tests/test_backend_integration_001.py` (`run_parity.py --backend-integration`). Verified on disposable PostgreSQL 18.4: `--backend-integration` 19 passed (exit 0), `--auth004` 182 passed / 32 skipped + 1 diagnostic + 32 NestJS parity (exit 0), `--vault002` 98 passed (exit 0), `--lab002` 9 passed / 1 Chromium `/login` timeout, `frontend-vite` 66 passed + build exit 0, `apps/android` `flutter analyze` 0 issues + 81 passed / 2 skipped, `apps/desktop` 7 Rust + 5 Vitest passed, `lab-gateway` 6 passed, `scripts/test_export_clean_source.py` 3 passed (64 subtests). Docker/Nginx not installed on Windows host; physical hardware and production remain BLOCKED. Next milestone: PROVIDER-001.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Audit. 374 git status entries preserved. No applicable AGENTS.md found. Source ZIP c8e2611a7f886b96c88ecc53c421c8178964390859dc898cc9a9086ce8a09b68 passed CRC, all 1435 members identical. Missing Nest Dockerfile, staging mismatch, role, host, migration and test-routing defects confirmed. C 37.6 GiB and D 146.1 GiB free. PostgreSQL 18.4, Node 24.19.0 and Python 3.14.6 available. WSL absent, Docker unavailable. Next reproduce LAB-002 unfiltered with PYTEST_ADDOPTS=-s -rs and AAROGEN_CLINICAL005_BROWSER=1, python -u backend-nest/test/run_parity.py --lab002. Preserve old 9 pass, 1 timeout. No production activation.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | LAB-002 unfiltered baseline 10 passed, 4 warnings in 240.12s exit 0. Chromium login timeout not reproduced. D:/AarogenDev/bifix/nginx-1.30.9 (official zip SHA256 db2abd0f1a9fcee92a07ecaeb929a721fe40efe1171ea8cecb3317297791559a) portable version confirmed. New Nest Dockerfile, guarded NEST_HOST, reader checks, TEST_ONLY settings guard, secure cookies, rate timeouts. Desktop debug 0.3.1 fixed https://127.0.0.1:18443 with fixture-specific certificate trust. Next apps/desktop/src-tauri cargo fmt, cargo test + clippy --locked --offline --features custom-protocol, apps/desktop npm.cmd test and npm.cmd run tauri -- build --debug --bundles nsis -- --offline. Configure restricted staging routes and isolated integration before native acceptance.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Desktop Rust 8 tests and Clippy passed. Vitest failed on exact 0.3.0 assertion (4 passed). Updated the visible and expected TEST ONLY version to 0.3.1, kept CSP checks. Next npm.cmd test and npm.cmd run tauri -- build --debug --bundles nsis -- --offline, then Nest build and Vite typecheck, lint, build and tests. WSL UAC cancelled exit 1. Docker HTTPS download interrupted and resumed. Current changes also cover integration factory, guarded migration job, synthetic worker and least privilege role SQL. Node CI target corrected for both repository and exported workflow.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Controlled staging runtime. Added backend/app/integration*.py, infrastructure/docker/postgres/integration-roles.sql, Compose, Nginx and container sources. backend/tests/integration_stage.py creates a transient local CA, no system trust edits. Next BIFIX_NGINX=D:/AarogenDev/bifix/nginx-1.30.9/nginx.exe python -u backend-nest/test/run_parity.py --backend-integration, using freshly initialized 18.4 and four restricted identities. Verify migrations, reader, worker, Nginx and route denial.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | First --backend-integration provisioning reached Alembic then failed with psycopg ProactorEventLoop on Windows. Fixed TEST ONLY PHR schema initialization using Windows SelectorEventLoop. Retrying same command bifix-bi2.log. Desktop 0.3.1 EXE and NSIS build passed offline. Local web builds in progress.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | BI2 Alembic and PHR migrated as restricted migrator. 20 passed, 2 failed. Runtime profile rejected inherited migration settings. TEST_ONLY job now excludes dotenv, test removes runner-only MIGRATION_DATABASE_URL from the allow case. New HTTPS path added to Windows, gateway delivery and Flutter integration fixtures. Installed unsigned Windows 0.3.1 in D:/AarogenDev/bifix/install-test, verified registry and 3 byte marker difference. Docker installer 4.102.0.247973 verified Docker Inc Valid 605010864 bytes 2316010B90643B9B762B57BB3B1711994A1B508478513D24CB63D6B24A9E2862. WSL elevation cancelled. Next --backend-integration rerun, then installed synthetic desktop and gateway through portable Nginx.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | BI3 reached 21 passes. Actual Nginx syntax valid but Windows CreateDirectory failed in the new per-test prefix. Added isolated temp folder to integration_stage.py. Next full LAB-002 + installed Windows + HTTPS + V2 restore run in bifix-https1.log. Exact PowerShell follows.

```powershell
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Docker Desktop per-user setup exit 0. Docker 29.10.1 and Compose 5.8.1 installed. config --quiet passed with random per-process non-production values. Linux pipe absent exit 1. wsl --status exit 50. No Docker engine acceptance. Added Redis live-test capability and exchange deadline, separate full report restore and .next-* / TLS / Redis archive exclusions. Next execute regression tasks in sequence. BIFIX-HTTPS tests and portal build use the same host. Commands below.

```powershell
python scripts/test_export_clean_source.py
Write-Output "END source exit $LASTEXITCODE"
ruff.exe check --no-cache --select S --output-format concise backend/app/integration.py backend/app/integration_worker.py backend/app/integration_migrate.py backend/app/core/config.py backend/app/core/rate_limit.py lab-gateway/aarogen_gateway
Write-Output "END Ruff exit $LASTEXITCODE"
Set-Location lab-gateway
python -m pytest -q tests/test_gateway002.py --tb=short --basetemp "$env:TEMP\bifix-worker-$([guid]::NewGuid())" -p no:cacheprovider
Write-Output "END queue exit $LASTEXITCODE"
Set-Location ../apps/android
dart.bat format integration_test/integration_booking_test.dart integration_test/lab005_live.dart
flutter.bat analyze --no-pub
Write-Output "END analyzer exit $LASTEXITCODE"
flutter.bat test --no-pub --concurrency=1 --reporter expanded
Write-Output "END flutter exit $LASTEXITCODE"
Set-Location ../..
$env:PYTEST_ADDOPTS='-rs'
$env:PYTHONUNBUFFERED='1'
$testList=@('SECURITY001','CLINICAL004','CLINICAL005','GATEWAY002','ANDROID006','branch-review','android002','vault002','auth004')
foreach($suite in $testList){
 $arg="--$suite"
 $flag="AAROGEN_${suite}_ONLY"
 if($suite -cmatch '^[A-Z]+\d+$'){
   $arg='--lab002'
   [Environment]::SetEnvironmentVariable($flag,'1','Process')
 }
 Write-Output "BEGIN $suite"
 python -u backend-nest/test/run_parity.py $arg
 Write-Output "END $suite exit $LASTEXITCODE"
 [Environment]::SetEnvironmentVariable($flag,$null,'Process')
}
```


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | HTTPS1 reached Nginx -t success, strict HTTPS readiness failed. 9 passed, 1 failed. Added certificate key usage and authority/subject key identifiers for strict path validation, readiness status diagnostics, retained chain verification. Replaced subprocess with Alembic command API, scoped Redis closure exception handling. Next repeat --backend-integration with fresh 18.4 then run selected suites recorded above.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | BI4 --backend-integration exited 0. 23 passed, 1 skipped (no redis-server), 6 warnings, 155.07 s. Strict TLS passed after ephemeral X.509 authority and certificate identifiers and key usage. Nginx 429, host validation, ownership denials, no-store, Next.js, Vite and Nest reader HTTP successful. Flutter analyzer clean, 81 passed + 2 live-only skips. Source tests 3 passed, gateway queue 6 passed. Next re-run installed synthetic Windows/Nginx and full LAB-002 command above in bifix-https2.log.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Installed client repeat

HTTPS2 passed web including seven logins, first DOM 8070 ms and interactive 8315 ms, then WebView2 receptionist and QR/virtual documents. One integration failure after that action at the generic visible wait in frontend/e2e/desktop002.mjs, 9 passed 1 failed. Now wait for settings/current completion and click visible sign out. Add selector/stage diagnostics. Retry unfiltered with same HTTPS command and existing signed-test-CA trust. Regression batch continues.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Staging and device handoff

ANDROID006 notification 9, branch-review 6, ANDROID002 30 plus 2 live Flutter contracts passed. HTTPS3 now passed installed receptionist logout and technician login, gateway signed send, duplicate, quarantine and review. Added web, desktop and LAB failure evidence under documentation. Next use only the existing AAROGEN_TEST_ONLY_API30 with pinned Nginx, fixed port 5556 and no snapshot writes, then restore verified Android package and close test resources. Integrated command after the unfiltered suite

```powershell
$env:GRADLE_OPTS='-Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```

Rerun Vite with QR wait adjusted using

```powershell
Set-Location frontend-vite
npm.cmd run test -- --no-file-parallelism --maxWorkers=1 --pool=threads --testTimeout=30000
```


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Move development storage and repeat acceptance

Host reported ~32.746 GiB free on C and 145.339 GiB on D. New temporary files use D:\AarogenDev\hp-local\tmp with private access. AVD manager could not move between volumes. Preparing a checked copy with a compatibility junction, preserving the SDK and Medium_Phone. AUTH-004 182 passed and 32 skipped in that suite. Clinical diagnostic 1 passed. HTTPS3 9 passed, 1 failed after successful native gateway operations. WebView2 retained a child at teardown. backend/tests/desktop001_acceptance.py now restricts cleanup to captured child PIDs matching this temporary WebView profile and still checks for leftovers. Repeat full LAB-002 HTTPS using the same command. Feature register added.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Restore refinement and storage

Full HTTPS4 reached V2, stale virtual job refusal and patient and Doctor retrieval. Failure at replay comparison after pg_restore, 9 passed 1 failed. Added synchronized pg_export_snapshot and schema-only mismatch diagnostics to backend/tests/integration_restore.py. Repeat unfiltered LAB-002 via HTTPS. AAROGEN test AVD and Rust/Cargo moved to protected D folder with double hash verification. AUTH-004 Nest 32 passed, Vault 98 passed. WSL elevation and all-users Docker elevation both returned Windows cancellation. Removal of new Docker per-user installation succeeded as authorized. Docker CLI and Compose retained on D, validated config exit 0, engine exit 1.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Storage and browser regression

The test AVD on D passed the second SHA verification for 44 files and is linked from its original path. Generated Android .dart_tool/flutter_build moved after both checks for 1057 files. C free 50.56 GiB during the move. No verified APK moved. Flutter launch now passes an explicit build environment to avoid forwarding application credentials. Next output .next-bifix is ignored. Ruff 0.15.1 scoped security checks passed. Next verify corrected Vite test wait with the recorded serial npm test command and start the test AVD for secure lab acceptance.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | HTTPS5 teardown

9 passed, 1 failed at WebView child shutdown despite completing the technician review. The profile can have child directories and utility descendants. Revised the test to capture the processes owned by this temporary profile before WM_CLOSE, check identity and wait for actual exit. Failure still reports remaining process names. Repeat the full unfiltered HTTPS test.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Storage migration verified

Android generated directories moved to D:\AarogenDev\hp-local\dev, with compatible NTFS junctions maintained in their original locations. Two full SHA checks each. flutter-build 1057 files, 5740300026 bytes. test-cache 25 files, 1591495336 bytes. abi-packages 9 files, 862281782 bytes. abi-source 1719 files, 630585724 bytes. android-app-build 1652 files, 2529826952 bytes. No original .aarogen-saved duplicate left by the successful move. C free 55.206 GiB at completion. Next boot the test AVD only, port 5556, no snapshots, then use the integrated pinned test described above. No changes to other AVDs or SDKs.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Isolating RLS schema mismatch

HTTPS6 passed browser release and native gateway but found exactly three differences in the SQL text of pg_policies after restore. booking_sandbox.version_notice publish and public clinical_consultations_select, clinical_prescriptions_select. No data, ACL or FORCE flag mismatch in the ledger. Test the same comparison on a separate newly migrated database via backend/tests/integration_fix.py test_policy_roundtrip, preserving policy predicates and grants.

```powershell
$env:PYTEST_ADDOPTS='-k test_policy_roundtrip'
python -u backend-nest/test/run_parity.py --backend-integration
```


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | PostgreSQL policy canonicalization

Independent restore reproduced the three differences. pg_dump redistributed array casts on consultation and prescription status and PostgreSQL flattened a nested AND on version_notice. Compare names, roles, modes, commands and every expression. Reparse both changed expressions with the PostgreSQL parser on the restored database using temporary view definitions, never alter RLS. Added a negative test for a changed predicate. Repeat test_policy_roundtrip before accepting restoration. Full Vite rerun passed 66 tests in 16 files in 974.75 s.


### 14 Dec 2026 | BACKEND-INTEGRATION-001-FIX | Policy regression and coordinated device run

Targeted --backend-integration -k test_policy_roundtrip 1 passed, 24 deselected in 28.26s. The changed condition was rejected. ADB identified the test AVD. The existing Android project's 8G Gradle maximum equals the host RAM. Limit heap to 1536 MiB in the child environment only. Run the full suite unfiltered on the emulator with a package preflight. No install of an unapproved package or change to verified files.

```powershell
$env:GRADLE_OPTS='-Dorg.gradle.jvmargs=-Xmx1536m -Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```


### 14 Dec 2026 23:47 | BACKEND-INTEGRATION-001-FIX | Resume with the Android device

Earlier run stopped while waiting for the emulator. On resume C has 60.075 GiB free and D has 119.675 GiB free. Verified all relocated folders. Restarted only AAROGEN_TEST_ONLY_API30 on D using -memory 2048 -cores 2 -no-snapshot -no-boot-anim -no-audio -no-window -gpu auto -port 5556. Boot and AVD checks passed. Next execute the same unfiltered pinned command from the preceding entry and check restore after policy normalization. No production access or new privileged installs.


### 14 Dec 2026 23:53 | BACKEND-INTEGRATION-001-FIX | Device checkout and remaining suites

TEST ONLY AVD boot took 44.411 s. No original com.aarogen.health package was installed after the interrupted session. Verified release files on disk remain in apps/android/build/verified. Active local log D:\AarogenDev\hp-local\logs\bifix-mob2.log. API, Nest, Nginx and Vite readiness passed. Credential-free Android build environment, ADB reverse only for 18443, verify package at teardown. Separate follow-up tests in backend/tests/android006_acceptance.py and backend/tests/gateway002_acceptance.py now cover restricted process restart with an expired lease and parameterized ASTM/HL7 integration. Replay, E2E and remaining work reports added. Run after the foreground acceptance completes to avoid memory pressure.

```powershell
$env:PYTEST_ADDOPTS='-s -rs'
$env:PYTHONUNBUFFERED='1'
$fail=0
foreach($suite in @('ANDROID006','GATEWAY002')){
 $flag="AAROGEN_$($suite)_ONLY"
 [Environment]::SetEnvironmentVariable($flag,'1','Process')
 Write-Output "BEGIN $suite"
 python -u backend-nest/test/run_parity.py --lab002
 if($LASTEXITCODE){$fail=1}
 Write-Output "END $suite exit $LASTEXITCODE"
 [Environment]::SetEnvironmentVariable($flag,$null,'Process')
}
exit $fail
```


### 15 Dec 2026 08:50 | BACKEND-INTEGRATION-001-FIX | Resume after interruption at Android instrumentation

mob2 compiled in 723.3s and installed the TEST ONLY test APK in 33.7s. No completed Android assertion and no running device, driver, pytest or nginx remain. The queued follow-up has a zero-length log. Re-execute the full non-mobile HTTPS LAB-002 to establish the populated replay and run the new worker and gateway tests on separate fresh clusters sequentially. Earlier successful suites are not repeated. D logs use the resume15 prefix.


### 15 Dec 2026 08:58 | BACKEND-INTEGRATION-001-FIX | Worker and gateway complete, populated backup retry

resume15-delivery recorded ANDROID006 10 passed / 17.48 s, GATEWAY002 3 passed / 12.61 s, both exit 0. HTTPS LAB-002 returned 9 passed, 1 failed in 97.60 s. Missing Windows print preview and a concurrent host exit masked the original failure. Guarded NoSuchProcess in backend/tests/desktop001_acceptance.py and synchronized each preview with enabled controls and previous proof removal in frontend/e2e/desktop002.mjs. Rerun full HTTPS, D log bifix-replay15.log. Then exercise the two Android phases using a single prebuilt debug test target to avoid repeated 723 s builds with live services.

```powershell
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```


### 15 Dec 2026 09:00 | BACKEND-INTEGRATION-001-FIX | Prebuild isolated TEST ONLY Android driver

The interrupted temporary app-debug.apk SHA-256 was 85072D84763BCD657524E0528914DEB82E1AA95EE76061DEF58C01ECF66F54FB. Preserve the separate verified APK. New test entry apps/android/integration_test/stage_device.dart uses booking and doctor tests with explicit completion, an emulator-private result and one-time nonce. backend/tests/integration_device.py creates a 4 h localhost certificate for the build. No app lib or clinical code changed. Logs on D under hp-local/logs/bifix-device15.log. Once compiled confirm the package against the exact synthetic AVD, run coordinated HTTPS and then remove temporary keys.

```powershell
$env:GRADLE_OPTS='-Dorg.gradle.jvmargs=-Xmx1536m -Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:BIFIX_DEVICE_RUN="$localRoot\tmp\aarogen-device-a979a889ca361da4548529d3f19fe3f3"
$ErrorActionPreference='Stop'
$env:AAROGEN_COMPACT_DEBUG='1'
python backend/tests/integration_device.py
if($LASTEXITCODE){exit $LASTEXITCODE}
Set-Location apps/android
flutter.bat build apk --debug --no-pub --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart
if($LASTEXITCODE){exit $LASTEXITCODE}
Copy-Item -LiteralPath build/app/outputs/flutter-apk/app-debug.apk -Destination "$env:BIFIX_DEVICE_RUN\device.apk" -ErrorAction Stop
(Get-FileHash "$env:BIFIX_DEVICE_RUN\device.apk").Hash
```


### 15 Dec 2026 09:04 | BACKEND-INTEGRATION-001-FIX | HTTPS preview confirmed, retry debug build with native stderr handled

replay15 9 passed, 1 failed in 184.23 s. Windows label, barcode, invoice and receipt passed. Technician received 429 at sample receipt. Keep the service limits, pace the synthetic desktop phase. First device15 PowerShell wrapper stopped at JVM informational stderr. Retry Gradle using explicit native exit status and existing per-run defines. D log bifix-device15b.log.

```powershell
$env:GRADLE_OPTS='-Dorg.gradle.jvmargs=-Xmx1536m -Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:BIFIX_DEVICE_RUN="$localRoot\tmp\aarogen-device-a979a889ca361da4548529d3f19fe3f3"
$ErrorActionPreference='Continue'
$env:AAROGEN_COMPACT_DEBUG='1'
if(!(Test-Path -LiteralPath "$env:BIFIX_DEVICE_RUN\defines.json")){throw "Missing device build defines"}
Set-Location apps/android
flutter.bat build apk --debug --no-pub --target-platform android-x64 --dart-define-from-file="$env:BIFIX_DEVICE_RUN\defines.json" -t integration_test/stage_device.dart
if($LASTEXITCODE){exit $LASTEXITCODE}
Copy-Item -LiteralPath build/app/outputs/flutter-apk/app-debug.apk -Destination "$env:BIFIX_DEVICE_RUN\device.apk" -ErrorAction Stop
(Get-FileHash "$env:BIFIX_DEVICE_RUN\device.apk").Hash
```


### 15 Dec 2026 09:05 | BACKEND-INTEGRATION-001-FIX | Respect the loopback booking quota window and recheck populated replay

booking/app.py uses 180 requests per shared peer per minute. The 429 is confirmed by the Windows error, the exact upstream source of the 429 is unproven. backend/tests/lab002_browser.py now waits for this private fixture window to expire before Windows, without changing any limits, resetting counters or resubmitting a mutation. backend/tests/integration_device.py, integration_stage.py and lab002_browser.py also support an optional pinned emulator driver. Retry the unfiltered non-mobile HTTPS command recorded above. D log bifix-window15.log.


### 15 Dec 2026 09:06 | BACKEND-INTEGRATION-001-FIX | Android debug APK built. Queue coordinated HTTPS only after the unfiltered suite stops

bifix-device15b.log exit 0, Gradle 61.6 s, SHA-256 DDDE85AB629E4A2C261DB5474D2C336F4B74497075C2F428E36CC1AA712756A4. This is a temporary debug instrumentation application, not a distributable. Run only on AAROGEN_TEST_ONLY_API30 emulator-5556 after checking existing package and reverse. Keep the existing verified APK. The isolated mobile rerun uses -k chromium to exercise patient booking, Windows, Web, gateway, doctor and restore in sequence. D log bifix-combined15.log. No other devices.

```powershell
$limit=(Get-Date).AddMinutes(10)
while(-not (Select-String -LiteralPath "$localRoot\logs\bifix-window15.log" -Pattern "^server stopped" -Quiet)){
 if ((Get-Date) -gt $limit){throw "Waited for lab runner"}
 Start-Sleep -Seconds 5
}
Start-Sleep -Seconds 4
$env:BIFIX_DEVICE_RUN="$localRoot\tmp\aarogen-device-a979a889ca361da4548529d3f19fe3f3"
$serial='emulator-5556'
$avd='AAROGEN_TEST_ONLY_API30'
function Confirm-StageEmulator {
  $value=(& $adb -s $serial emu avd name | Select-Object -First 1)
  if(-not $value -or $value.Trim() -cne $avd){throw 'Unexpected AVD'}
}
function Get-StagePackageHash {
 $pkg=(& $adb -s $serial shell pm path com.aarogen.health | Select-Object -First 1)
 if(!$pkg){return 'ABSENT'}
 if ($pkg -cnotmatch '^package:(/data/app/[a-zA-Z0-9._=~/+-]+/base\.apk)$'){throw 'Unsupported package location'}
 $result=(& $adb -s $serial shell sha256sum $Matches[1])
 if(!$result){throw 'Could not verify package'}
 ($result -split ' ')[0].ToUpperInvariant()
}
$ErrorActionPreference='Continue'
$apk=Join-Path $env:BIFIX_DEVICE_RUN 'device.apk'
$expected=(Get-FileHash -LiteralPath $apk).Hash
if($expected -ne 'DDDE85AB629E4A2C261DB5474D2C336F4B74497075C2F428E36CC1AA712756A4'){throw 'Unknown debug APK'}
if ((Get-FileHash apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk).Hash -ne 'C6ADDF635D09E15EF0602E36355EACA78BE6B3FBF6A22881CB87CD1C8E577F1C'){throw 'Verified APK mismatch'}
$active=(& $adb devices |Select-String 'emulator-5556')
if(!$active){
 if(Get-NetTCPConnection -LocalPort 5556,5557 -ErrorAction SilentlyContinue){throw 'Port busy'}
 $emu=Start-Process -FilePath "$sdk\emulator\emulator.exe" -ArgumentList @('-avd',$avd,'-port','5556','-memory','2048','-cores','2','-no-snapshot','-no-boot-anim','-no-audio','-no-window','-gpu','auto') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$localRoot\logs\boot15.log" -RedirectStandardError "$localRoot\logs\boot15-error.log"
 Write-Output "TEST ONLY emulator pid $($emu.Id)"
}
$limit=(Get-Date).AddMinutes(5)
while((Get-Date) -lt $limit){
 Start-Sleep -Seconds 5
 if($emu -and $emu.HasExited){throw 'Emulator exited'}
 if((& $adb devices | Select-String 'emulator-5556\s+device') -and ((& $adb -s $serial shell getprop sys.boot_completed) -eq '1')){break}
}
if((Get-Date) -ge $limit){throw 'Emulator boot timeout'}
Confirm-StageEmulator
if((& $adb -s $serial reverse --list | Where-Object { $_.Trim() })){throw 'Existing reverse, aborting'}
$previous=Get-StagePackageHash
Write-Output "TEST ONLY previous $previous"
if($previous -notin @('ABSENT','85072D84763BCD657524E0528914DEB82E1AA95EE76061DEF58C01ECF66F54FB','C6ADDF635D09E15EF0602E36355EACA78BE6B3FBF6A22881CB87CD1C8E577F1C',$expected)){throw 'Unknown installed app, aborting'}
if($previous -ne $expected){
 & $adb -s $serial install --no-streaming -r $apk
 if($LASTEXITCODE){throw "Install failed"}
}
if((Get-StagePackageHash) -ne $expected){throw 'APK did not match'}
Write-Output "TEST ONLY installed $expected"
$env:BIFIX_DEVICE_RUN="$localRoot\tmp\aarogen-device-a979a889ca361da4548529d3f19fe3f3"
$env:GRADLE_OPTS='-Dorg.gradle.jvmargs=-Xmx1536m -Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs -k chromium'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```


### 15 Dec 2026 09:09 | BACKEND-INTEGRATION-001-FIX | Source checks and interrupted scratch cleanup

Three source exclusion tests passed. Scoped Dart analysis for staged driver, fixture, booking and doctor reported no issues. Node syntax and Python test AST checks passed. Compared 123 Android files in the previous 001 archive. Changes confined to integration tests with no new app lib or main native sources. Old aarogen-auth-t_jlqd4h scratch had no process reference or reparse points, pg_ctl status 3 and an exact interrupted browser test marker. Removed only this private temporary test directory. Next collect the HTTPS and coordinated runs.


### 15 Dec 2026 09:13 | BACKEND-INTEGRATION-001-FIX | Android patient and installed Windows intake passed for the same booking

window15 returned 9 passed, 1 failed in 155.27 s. Waiting for the booking quota window alone was insufficient. The 429 moved to technician authentication. Paced gateway and intake WebView actions including print decisions in frontend/e2e/desktop002.mjs without any server policy changes. combined15 booted the known AVD in 55.821 seconds, confirmed the interrupted 85072D... APK, installed 189375078 bytes and verified DDDE85... against the prebuild. Flutter recorded TEST ONLY Android patient login UI on pinned HTTPS passed and Android patient reservation confirmed by UI, followed by a nonce-bound pass. The test found exactly one additional booking scoped to this lab, site and patient. Windows matched the reference, checked in, collected, created the invoice, recorded payment, showed PAID and signed out. WebView 1236 ms and login UI upper bound 1793 ms in this run. Next verify gateway, review and replay under the same run.


### 15 Dec 2026 09:15 | BACKEND-INTEGRATION-001-FIX | Coordinated Windows gateway phase passed

combined15 patient web history confirmed the Android booking and Windows order. The booking window wait was 24 s. Paced Windows authentication, all four virtual previews, technician sample receipt, invalid and duplicate barcode checks, the protected gateway queue, signed ingestion, duplicate and quarantine checks and the Windows staged-result review all passed. Both Windows stages exited. Await mobile and restore results. Existing limits are intact.


### 15 Dec 2026 09:18 | BACKEND-INTEGRATION-001-FIX | Coordinated clinical workflow and populated restore PASS

combined15 exit 0, 1 passed, 9 deselected, 4 warnings in 345.12 s. Both nonce-bound phases passed. REPORT_RELEASED and REPORT_CORRECTED persisted. V1 and V2 patient and doctor checks, stale print rejection, incorrect source denial, consent revocation and logout passed. PostgreSQL restore required clinical consultation and prescription rows. All row hashes, RLS policies and flags, grants, audit, gateway, ciphertext and Ed25519 V1/V2 verified. Restore the preserved Android FIX-02 debug app to this synthetic AVD after digest checks and stop it. Repeat the unfiltered HTTPS LAB-002 to close the earlier 9/1 runs. D logs bifix-restoreavd15 and bifix-final15.

```powershell
$env:BIFIX_DEVICE_RUN="$localRoot\tmp\aarogen-device-a979a889ca361da4548529d3f19fe3f3"
$serial='emulator-5556'
$avd='AAROGEN_TEST_ONLY_API30'
function Confirm-StageEmulator {
  $value=(& $adb -s $serial emu avd name | Select-Object -First 1)
  if(-not $value -or $value.Trim() -cne $avd){throw 'Unexpected AVD'}
}
function Get-StagePackageHash {
 $pkg=(& $adb -s $serial shell pm path com.aarogen.health | Select-Object -First 1)
 if(!$pkg){return 'ABSENT'}
 if ($pkg -cnotmatch '^package:(/data/app/[a-zA-Z0-9._=~/+-]+/base\.apk)$'){throw 'Unsupported package location'}
 $result=(& $adb -s $serial shell sha256sum $Matches[1])
 if(!$result){throw 'Could not verify package'}
 ($result -split ' ')[0].ToUpperInvariant()
}
Confirm-StageEmulator
if((& $adb -s $serial reverse --list | Where-Object { $_.Trim() })){throw 'Unexpected reverse'}
$verified='apps/android/build/verified/AAROGEN-ANDROID-007-FIX-02-debug.apk'
if((Get-FileHash -LiteralPath $verified).Hash -ne 'C6ADDF635D09E15EF0602E36355EACA78BE6B3FBF6A22881CB87CD1C8E577F1C'){throw 'Unexpected original'}
if((Get-StagePackageHash) -ne 'DDDE85AB629E4A2C261DB5474D2C336F4B74497075C2F428E36CC1AA712756A4'){throw 'Unexpected test package'}
& $adb -s $serial shell am force-stop com.aarogen.health
& $adb -s $serial install --no-streaming -r $verified
if($LASTEXITCODE){throw 'Verified APK restore failed'}
Confirm-StageEmulator
if((Get-StagePackageHash) -ne (Get-FileHash -LiteralPath $verified).Hash){throw 'Restored hash did not match'}
Write-Output "TEST ONLY verified APK reconfirmed"
& $adb -s $serial emu kill
if($LASTEXITCODE){throw 'AVD shutdown failed'}

# Fresh process
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:BIFIX_HTTPS='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\bifix\install-test\aarogen-desktop.exe'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```


### 15 Dec 2026 09:20 | BACKEND-INTEGRATION-001-FIX | Synthetic device restored and temporary test trust removed

Android SDK 36.0.0 aapt and apksigner returned both debug packages 0.9.2+11, three ABIs, v2 verified and one signer. Verified app restored to the emulator, installed digest C6ADDF635D09E15EF0602E36355EACA78BE6B3FBF6A22881CB87CD1C8E577F1C matched, reverse list empty, emulator stopped. Five files of the exact temporary build directory (including localhost test keys and test APK copy) were removed after verification. At 09:19 C free 60.14 GiB and D 119.29 GiB. Eight D development directories confirmed. git diff --check on reviewed paths, Node syntax and Python AST checks exit 0. Full HTTPS final15 in progress. Next close the temporary Windows test installation after its last run and produce the clean source export.


### 15 Dec 2026 09:26 | BACKEND-INTEGRATION-001-FIX | Full HTTPS suite PASS. Prepare final source handover

final15 exit 0, unfiltered 10 passed with 4 warnings in 200.37 s including browser V1/V2, virtual print refusal, native gateway and DB replay. The registered temporary 0.3.1 Windows test application was removed after hash and identity checks, exit 0. The D artifacts were reverified against documentation/AAROGEN_DESKTOP_HTTPS_ACCEPTANCE.md. Updated all relevant reports including the 16 verdicts and 54 feature rows. Final local package target D:\AarogenDev\hp-local\AAROGEN-BACKEND-INTEGRATION-001-FIX-source.zip. Run scripts/test_export_clean_source.py, scripts/export_clean_source.py --out $out and scripts/check_gateway002_export.py $out under python. Verify ZIP CRC, all 17 reports, sources, migration count, baseline differences and SHA-256. No release or provider activation. Docker, WSL, live Redis and Linux image evidence remain blocked.


### 15 Dec 2026 09:26 | BACKEND-INTEGRATION-001-FIX | Final source export verified | milestone PARTIAL | production BLOCKED

15 December final artifact D:\AarogenDev\hp-local\AAROGEN-BACKEND-INTEGRATION-001-FIX-source.zip with adjacent .zip.sha256. SHA-256 ef2a9fc0d994623eb4e157c3ec2499f255bb1d684e3bfecbc12831d9b13d9261. Size 6,335,286 bytes, 1,468 files. Exclusion tests 3 passed in 0.133 s. Local ZIP safety scanner, duplicate/path checks, CRC and exact 17 handover documents plus key source matches passed. All 1,435 baseline entries present. 30 migration Python files counted. This post-packaging receipt is intentionally outside the ZIP. Measured free space C 59.81 GiB, D 119.36 GiB, about 27.06 GiB more free on C than at relocation start.

Stop at BACKEND-INTEGRATION-001-FIX. The 16 verdicts are in AAROGEN_BACKEND_INTEGRATION_001_FIX_CLOSURE.md. Do not repeat completed tests unless relevant sources change. Next unresolved step requires interactive Windows UAC for the previously cancelled WSL and D-targeted Docker setup. No restart or license acceptance without the owner. Then verify fresh isolated Linux containers and authenticated Redis before reassessing the milestone. External providers, production and real clinical activation remain blocked. No PROVIDER-001 work started.


### 15 Dec 2026 13:50 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Initial read-only audit and new authority

C 59.399 GiB free of 258.209, D 119.426 GiB free of 216.735. Healthy NTFS. 8 GiB physical, 7.65 GiB visible and 0.88 GiB free at first check. Git main a03abf7 in parent Abhi, 90 modified and 364 untracked files under the project. Previous 1468-entry export verified CRC and SHA-256 ef2a9fc0d994623eb4e157c3ec2499f255bb1d684e3bfecbc12831d9b13d9261. Only the later checkpoint differed. Prior combined15 and final15 logs corroborate 1 selected case passed and 10/10 passed respectively. Eight junctions resolve into D hp-local/dev with zero nested directory redirects. Four older C test PG roots report pg_ctl 3 and remain protected. No files removed. Docker CLI 29.10.1, Compose 5.8.1, engine exit 1, WSL status 50. Owner separately authorized WSL/VMP and signed Docker UAC this turn, no restart or agreement acceptance. Next configure private process-local cache paths, prepare a noncanonical D snapshot and run the approved system setup in sequence. Production stays blocked.


### 15 Dec 2026 13:52 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | WSL gate and disk check

D cache seeding started only in D:\AarogenDev\hp-local\storage-001. Original caches untouched. C 59.369 GiB and D 119.05 GiB free during copy, 0.86 GiB memory available. The previous WSL status was 50. Microsoft Windows signature Valid. Fresh component-specific UAC authorization received for WSL 2 and the required Virtual Machine Platform. Next run wsl.exe --install --no-distribution --web-download once. No automatic restart, no Linux distribution or license acceptance.


### 15 Dec 2026 13:54 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Windows WSL cancellation and Docker approval gate

Windows returned The operation was canceled by the user for the single approved WSL attempt. WSL status remains 50. No more WSL retries. C 59.382 GiB free, D 118.293 GiB free. Signed Docker Inc 4.102.0.247973 installer matched 2316010B90643B9B762B57BB3B1711994A1B508478513D24CB63D6B24A9E2862. Plan one separately authorized interactive UAC request with install --backend=wsl-2 --installation-dir=D:\AarogenDev\Docker --wsl-default-data-root=D:\AarogenDev\DockerData. No license switch, no automatic reboot. The WSL runtime is still unavailable. Linux acceptance cannot be inferred from an installer exit.


### 15 Dec 2026 13:56 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Container gate BLOCKED and provider hardening start

Before launching Docker, a PowerShell parsing error was corrected. No setup ran in that command. The single actual UAC request for the signed Docker installer returned Windows cancellation. D:\AarogenDev\Docker and DockerData are new empty private destinations. Engine info exit 1, WSL 50. C 59.408 and D 117.896 GiB free during cache copy. No automatic reboot or consent. Do not keep prompting. Next add multi-process and HTTP coverage for an opt-in real Redis fixture and validate the independent provider transport boundary with synthetic tests. Source under backend/app/services, backend/app/integration_worker.py, backend/tests and infrastructure/docker. Do not start external transports or change clinical settings.


### 15 Dec 2026 13:59 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Regression and storage preservation

The owner chose to retain both generated Webpack caches. No C deletions authorized or performed. New changes include explicit synthetic-only worker modes, generic SMS wording and logging, a data-only push envelope, bounded provider receipt validation and offline tests. integration_redis.py adds process contention, HTTP 429 on outage, restart and SQL fallback probes. Run the affected suites sequentially on fresh D test clusters. Exact log D:\AarogenDev\hp-local\logs\storage001-regression.log. No live external credentials.

```powershell
$env:PG_BINDIR='D:\Program Files\PostgreSQL\18\bin'
$env:JAVA_HOME='D:\Program Files\Android\Android Studio\jbr'
$env:LOG_LEVEL='WARNING'
$env:Path="$env:USERPROFILE\.cargo\bin;$env:PG_BINDIR;$env:Path"
$env:CARGO_HOME='D:\AarogenDev\cargo-cache'
$env:CARGO_TARGET_DIR='D:\AarogenDev\desktop-target'
$env:CARGO_BUILD_JOBS='2'
$env:npm_config_cache='D:\AarogenDev\npm-cache'
$env:npm_config_audit='false'
$env:npm_config_offline='true'
$env:TEMP="$localRoot\tmp"
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
$env:PYTHONUNBUFFERED='1'
$env:BIFIX_NGINX='D:\AarogenDev\bifix\nginx-1.30.9\nginx.exe'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:PYTEST_ADDOPTS='-rs'
$fail=0
foreach($job in 'backend-integration','ANDROID006','android002','auth004'){
 Write-Output "BEGIN $job"
 $flag="--$job"
 if($job -ceq 'ANDROID006'){$env:AAROGEN_ANDROID006_ONLY='1';$flag='--lab002'}
 python -u backend-nest/test/run_parity.py $flag
 $code=$LASTEXITCODE
 Write-Output "END $job exit $code"
 if($code){$fail=1}
 [Environment]::SetEnvironmentVariable("AAROGEN_ANDROID006_ONLY",$null,"Process")
}
exit $fail
```


### 15 Dec 2026 14:05 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Backend host acceptance and Compose assertions

New --backend-integration run exit 0. 40 passed, 1 skipped, 6 warnings in 149.52 s including the offline provider cases, HTTP 429 and Nginx Next and Vite readiness. Redis executable absent, live test skipped. Compose v5.8.1 config --format json verified 9 services, isolated volumes, loopback mappings, internal networks, synthetic worker and migration dependencies. Container verdict BLOCKED. Added storage audit, rollback, installer, container, provider and Redis reports. Next confirm remaining regressions, then verify offline caches and an inactive D source snapshot. Neither C Webpack cache is to be deleted.


### 15 Dec 2026 14:06 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | D storage profile smoke test

Verified Gradle modules-2 2311 files 1454608223 bytes and Gradle wrapper 685 files 296374265 bytes with per-file SHA-256. D Pub copy still active. No original removed. Next dot-source scripts/Use-AarogenDev.ps1 in a new process, verify nine paths, rustc, cargo, rustup, pip and npm cache resolution, AVD listing and gradlew.bat --offline --version. No compilation or real device action. D 117.522 and C 59.413 GiB free at last check.


### 15 Dec 2026 14:09 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Prepare the private D working snapshot

Nine process paths verified, offline Gradle 9.5.0 wrapper loaded from D, stable Rust and cargo 1.100.1, pip/npm caches resolved, both AVD descriptors visible. Current preserved APK and two Windows artifact digests matched. Notification suite 10 passed, Android backend 30 passed, both Flutter contract tests passed. C 59.426 GiB free and D 117.174 GiB free. Prepare D:\AarogenDev\workspace\medconnect-india with Git at D:\AarogenDev\workspace because the existing Git root is Abhi. No change to the canonical C workspace. Create one no-checkout local snapshot with independent Git objects, remove the temporary origin, disable pushes, copy tracked and nonignored working files and compare all hashes and status. After tests synchronize only new handover records from C, then recheck. No deletions.


### 15 Dec 2026 14:12 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | D Git snapshot verified, earlier status discrepancy resolved

A private snapshot was created under D:\AarogenDev\workspace with the medconnect-india subfolder. 1,479 tracked and nonignored working files, 36,277,674 bytes, SHA-256 matched for every file. Main a03abf7 and five commits. git fsck --full exit 0. No D remote. --porcelain listed 464 changes vs 462 because frontend/next-env.d.ts and frontend/tsconfig.json showed stat-only marks on C. Identical SHA-256 and index object IDs, both LF, empty numstat for the pair. Complete git diff --binary was identical at 392,597 bytes, --stage, --others and rev-list --all also identical. No Git reset or source change. Snapshot checkpoint hash b96c429e4c8ce6a16b8ab2d4a1452ebbf21a62c3cd2266e6eed4f962ce03bdd0. C 59.404 and D 117.153 GiB free. Only newly written handover records will need one-way refresh after final tests. No canonical switch.


### 15 Dec 2026 14:16 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Historical schema coverage

AUTH-004 197 passed, 32 schema skips, 9 warnings in 268.79 s. Independent diagnostic 1 passed in 1.36 s. Run the missing schema groups in the supported CLINICAL004 and VAULT002 jobs to verify the D test-databases path and the provider-related object store, key and scanner contracts. Follow-up starts after AUTH-004. C 59.402 GiB and D 117.101 GiB free on last reading. D log storage001-isolated.log.

```powershell
. .\scripts\Use-AarogenDev.ps1
$env:TEMP=Join-Path $aarogenProfileRoot 'test-databases'
$env:TMP=$env:TEMP
$env:TMPDIR=$env:TEMP
$env:LOG_LEVEL='WARNING'
$env:PYTHONUNBUFFERED='1'
$env:PYTEST_ADDOPTS='-rs'
$end=(Get-Date).AddMinutes(5)
while(!(Select-String -Path "$localRoot\logs\storage001-regression.log" -Pattern '^END auth004 exit' -Quiet)){
 if((Get-Date) -gt $end){throw 'Waiting for previous suite'}
 Start-Sleep -Seconds 4
}
Write-Output "BEGIN isolated CLINICAL004"
$env:AAROGEN_CLINICAL004_ONLY='1'
python -u backend-nest/test/run_parity.py --lab002
$clinical=$LASTEXITCODE
Write-Output "END CLINICAL004 exit $clinical"
[Environment]::SetEnvironmentVariable('AAROGEN_CLINICAL004_ONLY',$null,'Process')
Write-Output "BEGIN isolated VAULT002"
python -u backend-nest/test/run_parity.py --vault002
$vault=$LASTEXITCODE
Write-Output "END VAULT002 exit $vault"
if($clinical -or $vault){exit 1}
exit 0
```


### 15 Dec 2026 14:21 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | Isolated tests finished and offline client checks queued

Fresh D test-databases runs had CLINICAL004 1 passed in 13.81 s and VAULT-002 98 passed in 97.03 s, both exit 0. Public relation, column and ACL snapshot matched before and after Vault. Nest parity 32 passed, 0 skipped. D Pub hosted and hosted-hashes copies verified 31,726 and 220 files. Next check locked offline Flutter package resolution and startup tests in private D smoke scratch, then npm cache and desktop frontend tests plus offline Cargo manifest. No emulator, heavy compile, direct release or edits in the snapshot. D log storage001-profile.log. C 59.399, D 117.033 GiB before final cache steps.

```powershell
. .\scripts\Use-AarogenDev.ps1
$env:npm_config_offline='true'
$env:PYTHONUNBUFFERED='1'
$env:CARGO_NET_OFFLINE='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$testBase=Join-Path $aarogenProfileRoot 'android-smoke'
if(Test-Path -LiteralPath $testBase){throw 'Preserve previous smoke'}
$src=Join-Path (Get-Location) 'apps\android'
[void](New-Item -ItemType Directory -Path "$testBase\test" -ErrorAction Stop)
foreach ($entry in 'pubspec.yaml','pubspec.lock','lib','assets'){
 Copy-Item -LiteralPath (Join-Path $src $entry) -Destination $testBase -Recurse -ErrorAction Stop
}
foreach($name in 'gateway002_startup_test.dart','support.dart'){
 Copy-Item -LiteralPath "$src\test\$name" -Destination "$testBase\test" -ErrorAction Stop
}
$lock=(Get-FileHash "$src\pubspec.lock").Hash
Push-Location $testBase
flutter.bat pub get --offline --enforce-lockfile
if($LASTEXITCODE -ne 0){throw 'Offline Flutter dependency resolution failed'}
if((Get-FileHash 'pubspec.lock').Hash -ne $lock){throw 'Lockfile mismatch'}
Write-Output "D flutter locked offline PASS"
flutter.bat test --no-pub --concurrency=1 --reporter expanded test/gateway002_startup_test.dart
if($LASTEXITCODE -ne 0){throw 'Startup widget tests failed'}
Write-Output "D startup PASS"
Pop-Location
$npmCount=(npm.cmd cache ls | Measure-Object).Count
if($LASTEXITCODE -ne 0 -or $npmCount -eq 0){throw 'npm cache inspection failed'}
Write-Output "D npm cache entries $npmCount"
cargo metadata --offline --locked --no-deps --format-version 1 --manifest-path apps/desktop/src-tauri/Cargo.toml | Out-Null
if($LASTEXITCODE -ne 0){throw 'Cargo metadata failed'}
Write-Output "D cargo manifest PASS"
Push-Location apps/desktop
npm.cmd run test
if($LASTEXITCODE -ne 0){throw 'Desktop tests failed'}
Pop-Location
Get-PSDrive C,D|ForEach-Object {Write-Output "$($_.Name): used $([math]::Round($_.Used/1GB,3)) free $([math]::Round($_.Free/1GB,3)) GiB"}
Get-CimInstance Win32_OperatingSystem|ForEach-Object {Write-Output "RAM total $([math]::Round($_.TotalVisibleMemorySize/1MB,2)) free $([math]::Round($_.FreePhysicalMemory/1MB,2)) GiB"}

```


### 15 Dec 2026 14:35 | STORAGE-001 / BACKEND-INTEGRATION-001-FINAL / PROVIDER-001 readiness | CLOSURE COMPLETE

Verified completion of all queued D-profile offline checks (`D:\AarogenDev\hp-local\logs\storage001-profile.log`: `D flutter locked offline PASS`, `gateway002_startup_test.dart` 2 passed, `D npm cache entries 199`, `D cargo manifest PASS`, `aarogen-desktop@0.3.1` 5 passed). Measured current volumes: `C:` `198.82 GiB` used / `59.38 GiB` free; `D:` `100.07 GiB` used / `116.66 GiB` free; RAM `7.65 GiB` visible. Confirmed all 8 NTFS junctions into `D:\AarogenDev\hp-local\dev` and all 10 `storage-001` directories. Completed the remaining two required handover reports (`documentation/AAROGEN_STORAGE_001_BEFORE_AFTER.md` and `documentation/AAROGEN_BACKEND_INTEGRATION_001_FINAL_REPORT.md`). WSL (`wsl --status` exit 50), Docker Engine (exit 1), live Redis, external providers (`PROVIDER-001`), physical hardware, and production activation remain BLOCKED. Stopping at STORAGE-001 + BACKEND-INTEGRATION-001-FINAL + PROVIDER-001 readiness.


### 15 Dec 2026 | PROVIDER-001 | CLOSURE COMPLETE (Synthetic Verified / Live Providers & Production BLOCKED)

Implemented and verified PROVIDER-001: extended `Settings` (`backend/app/core/config.py`) and `backend/.env.example` with explicit provider modes and fail-closed production/staging validation; hardened SMTP delivery (`backend/app/services/reset_mail.py`) with header-injection rejection and production mock prohibition; added `CallbackReplayGuard` (`backend/app/services/provider_callbacks.py`) with HMAC-SHA256, 120s freshness, and replay rejection; added redacted operational monitoring (`backend/app/services/provider_registry.py`, `GET /api/v1/providers/status` in `backend/app/api/v1/providers.py`) gated to active `LAB_ADMIN` staff; and verified via `backend/tests/test_provider_001.py`.

Verified on disposable PostgreSQL 18.4 (`D:\AarogenDev\hp-local\storage-001\test-databases`): `--backend-integration` 45 passed / 1 skipped (live Redis) in 78.82s, `ruff --select S` clean, `--auth004` 202 passed / 32 skipped + 1 diagnostic + 32 NestJS parity, `--vault002` 98 passed, `ANDROID006` 10 passed, `CLINICAL004` 1 passed, `CLINICAL005` 3 passed, `GATEWAY002` 3 passed, `lab-gateway` 6 passed, `test_export_clean_source.py` 3 passed (73 subtests), `frontend-vite` typecheck/lint/66 tests/build passed, `frontend` Next.js lint/tsc passed, `apps/desktop` 8 Rust + Clippy + 5 Vitest passed, `apps/android` `flutter analyze` 0 issues + 81 passed / 2 skipped. Clean source export `D:\AarogenDev\hp-local\AAROGEN-PROVIDER-001-source.zip` (1,500 entries, 6,383,787 bytes, `testzip()` PASS, SHA-256 `3d606a593c99efbaf1af1ece531a057bfb346eaf8c47c2d10f913c0f77634107`). C Drive 63.52 GiB free, D Drive 114.86 GiB free. Live external providers, WSL, Docker Engine, live Redis, physical hardware, and production remain BLOCKED. Next milestone: FINANCE-001.


### 15 Dec 2026 | FINANCE-001 | CLOSURE COMPLETE (Synthetic Verified / Live Payments & Production BLOCKED)

Implemented and verified FINANCE-001: Alembic migration `0030_finance_001` (six `FORCE ROW LEVEL SECURITY` tables: `finance_payment_orders`, `finance_payment_events`, `finance_refund_requests`, `finance_ledger_entries`, `finance_settlement_batches`, `finance_settlement_items`), exact integer minor-unit arithmetic and `SyntheticPaymentGateway` (`backend/app/services/finance_gateway.py`), immutable double-entry ledger & segregation-of-duties refund service (`backend/app/services/finance_service.py`), authenticated `/api/v1/finance/*` router (`backend/app/api/v1/finance.py`), `endpoints.finance` in `frontend-vite/src/lib/api/endpoints.ts`, and `backend/tests/test_finance_001.py`.

Verified on disposable PostgreSQL 18.4 (`D:\AarogenDev\hp-local\storage-001\test-databases`): `--backend-integration` 47 passed / 1 skipped (live Redis) in 31.19s, `ruff --select S` clean, `--auth004` 203 passed / 33 skipped + 1 diagnostic + 32 NestJS parity, `frontend-vite` typecheck/lint/66 tests/build (`5.74s`) passed. Preserved Android `0.9.2+11` and Windows `0.3.1` verified artifacts. Clean source export `D:\AarogenDev\hp-local\AAROGEN-FINANCE-001-source.zip` (1,525 entries, 6,414,292 bytes, `testzip()` PASS, SHA-256 `fdfcbcdf71b23cca41240221518e58638c55cc8f0214785fc9b8d25219017709`). C Drive 61.62 GiB free, D Drive 114.85 GiB free. Live payment providers, WSL, Docker Engine, live Redis, and production remain BLOCKED. Next milestone: ADMIN-001.


### 15 Dec 2026 | FINANCE-001-FIX + ADMIN-001 | CLOSURE COMPLETE

Implemented and verified FINANCE-001-FIX (Web Financial UI `PatientBillingPage.tsx` at `/patient/billing`, `LabFinancePage.tsx` at `/lab/finance`, `financeAdmin001.test.tsx`) and ADMIN-001 (`0031_admin_001.py`, `backend/app/api/admin_access.py`, `backend/app/api/v1/admin.py`, `frontend-vite/src/pages/admin/AdminPortal.tsx` at `/admin/*`, `ProtectedRoute.tsx`, `backend/tests/test_admin_001.py`).

Verified on disposable PostgreSQL 18.4 (`D:\AarogenDev\hp-local\storage-001\test-databases`): `--backend-integration` 48 passed / 1 skipped (live Redis) in 35.38s, `ruff --select S` clean, `--auth004` 203 passed / 34 skipped + 1 diagnostic + 32 NestJS parity, `frontend-vite` `tsc --noEmit` + `eslint` + `tsc -b && vite build` (`5.98s`) + `financeAdmin001.test.tsx` 3 passed (prior 16 Vitest files passed `66/66`). Preserved Android `0.9.2+11` and Windows `0.3.1` verified artifacts. Clean source export `D:\AarogenDev\hp-local\AAROGEN-FINANCE-001-FIX-ADMIN-001-source.zip` (1,556 entries, 6,448,490 bytes, `testzip()` PASS, SHA-256 `1ad8de0986c4301013977362e9abae7ca016e3a4fe3d534faf2ebd1b49ac41d2`). C Drive 62.75 GiB free, D Drive 114.84 GiB free. Native Android/Desktop new `FINANCE-001` checkout screens remain PARTIAL; live providers, WSL, Docker Engine, live Redis, physical hardware, and production remain BLOCKED. Next milestone: SECURITY-002.


### 19 Dec 2026 21:38 | NATIVE-ACCEPTANCE-001 | Entry audit on c95153b with existing uncommitted 0034 changes preserved. Recheck integration against disposable D PostgreSQL before native GUI. No external services.


### 19 Dec 2026 21:49 | NATIVE-ACCEPTANCE-001 | Incorrect to_regproc signature caused 6 hidden skips. New to_regprocedure check passed 7/7, fails closed on current integration schema. Android stale receipt reproduced then 2/2 targeted tests passed. Unsigned TEST ONLY Windows 0.4.4 installed on D for WebView2 and browser trial. No production activation.


### 19 Dec 2026 22:08 | NATIVE-ACCEPTANCE-001 | 62 passed + 1 live Redis skip. Synthetic finance DB restore 6 ledger entries, 1 refund, 12 audit events, 0 unbalanced. combo1 linked Android reserve, installed Tauri intake, Android pending/restart/capture/refund and Windows branch review. Missing Vite lab sandbox finance route corrected. combo2 timing race on an empty ChoiceChip finder corrected. Flutter TLS helper relative path missing on D during first suite. Credential-free debug APKs and test-signed release bundle in progress. GUI and database reruns remain open.


### 20 Dec 2026 16:24 | NATIVE-ACCEPTANCE-001 | Local TEST ONLY. Installed 0.4.5 fixed settlement response handling. WebView2 finance, separate revocation/offline and Admin Chromium including restored audit passed. Flutter 83 passed, two live tests executed separately. Vite 69 passed after runner timeout retry. LAB-002 10 passed. combo21 registered through Android and verified one payment, refund, Windows custody, gateway, Chromium receipt. Old fixed patient name in the doctor test replaced with consent and Health ID validation. combo22 halted during Gradle. combo23 resumes using the pinned driver. AAB failed on stale dev-only registrant with --no-pub. Rebuild using release tooling. Production BLOCKED.


### 20 Dec 2026 16:33 | NATIVE-ACCEPTANCE-001 | 16:33 resumption. combo23 used existing TEST ONLY stage 8FD4129A... dated 13:10 with corrected doctor identity selection. Android 4/4, Windows intake and pending checkout observed. All four archive APKs and both versions of EXE and NSIS rehashed against ARTIFACTS. The registered patient is now linked across clients. Continue from the last confirmed exit marker in the private log directory. No changes to clinical configuration.


### 20 Dec 2026 16:41 | NATIVE-ACCEPTANCE-001 | combo23 registered with Android OTP through corrected V2, revoked consent denial and net 9050 / independent actors SQL checks. Final UI test picked the first receipt after a second paid booking and failed. Scoped to original order and completed status in integration_booking_test.dart. combo24 stage SHA-256 077CFF68395A09042DFFAECEDD7275174DA7EBC8DCB71A7BCB7699060535A730. After combo24 check na01-phr24.log. All six report files exist. Pending fresh launch trials, release AAB verification and clean source export.


### 20 Dec 2026 16:51 | NATIVE-ACCEPTANCE-001 | adm24 passed (ordinary patient 403, stale second tab 409, protected self 403, DB state, audit restore). combo24 hit a missing Health ID result during recovery. A bounded UI wait now checks completion without resending OTP. combo25 in progress. Check private logs na01-combo25, phr25, measure25 for exit evidence. Build AAB using flutter pub get --offline --enforce-lockfile followed by flutter build appbundle --release with AAROGEN_PACKAGING_TEST=1, without --no-pub. Verify signer and scripts/Native001Bundle.java before recording build. Still TEST ONLY.


### 20 Dec 2026 17:01 | NATIVE-ACCEPTANCE-001 | PASS combo25 exit 0. 4 emulator account tests, both opt-in Flutter tests, one linked case passed in 461.48 s. OTP to same patient, Windows 0.4.5, Android double tap and restart, independent refund, signed gateway, QC, browser V1/V2, Android revoked access and selected receipt net 9050, SQL join, restored content, ACL, RLS and Ed25519 signatures. Current test package 077CFF68... for stage. Next check phr25, measure25, bundle25 logs on D. Production BLOCKED.


### 20 Dec 2026 17:08 | NATIVE-ACCEPTANCE-001 | PHR25 verified Android system picker, synthetic upload/download, ownership checks, consent, expired session recovery, lost-response recovery, encrypted backup and doctor key rotation refusal. Restart pending at this checkpoint. Queued after successful PHR are measure25 (universal guard and loopback welcome trials) and bundle25 (Flutter analyze, release-aware TEST ONLY AAB). Source exclusion 3 tests and measurement helper 4 passed. Finalize docs and export only after examining those results.

### 20 Dec 2026 17:55 | NATIVE-ACCEPTANCE-001

TEST ONLY. phr25 passed including encrypted import after restart. measure25 completed with two universal cold-start timeouts and nine successful debug welcome launches. bundle25 validated the test-signed AAB and three ABIs. six45b exercised all six workspaces on the installed 0.4.5 client. adm26 revealed missing protected-account denial audit records. Fixed the three denials and verified identities and state before and after pg_restore in adm27. reg27 passed 62 with one missing Redis skip. fault28 confirmed a failed Android payment with no posting, then pending and capture reply loss. The test missed Cancel after reaching the reconciled receipt. A separate driver rebuild is under way for fault29 on the dedicated emulator. Retain the unconfigured universal APK on D. No production or provider activation.

### 20 Dec 2026 18:02 | NATIVE-ACCEPTANCE-001

TEST ONLY. fault29 passed on a new seeded patient in 296.12 s. A failed attempt posted nothing. A separate pending order survived restart. One real verification response was discarded by the test client after the server committed. Retry showed a single payment. Refund draft dismissal, request, review, independent approval, reports, restored balances, failed and partially refunded orders verified. Universal TEST ONLY APK restored and matched on API 30 before emulator shutdown. Next check na01-idle30.log and finalize the source ZIP.

### 20 Dec 2026 18:24 | NATIVE-ACCEPTANCE-001

Installed Windows 0.4.6 is the current TEST ONLY build. NSIS current-user upgrade exited 0. Verified the installed badge, manifest versions and 13 retained file hashes. The 0.4.5 installed pair is safely copied beside the original archives. First idle observation timed out. An instrumented retry verified zero input, sign-in at 300.047 s, cleared state and server revocation. 0.4.6 role transition and finance tests passed. fin46 confirmed separate refund actors, settlement resolution and balanced journals. Detailed six46 GUI retest is next. Production remains BLOCKED.

### 20 Dec 2026 18:27 | NATIVE-ACCEPTANCE-001

six46 passed the installed 0.4.6 operations and change workflows for all six roles and the independent browser V1/V2 checks. 1 passed, 9 deselected in 161.27 s. The 27 verdicts comprise 12 VERIFIED WITH LIMITATIONS, 12 PARTIAL, 1 NOT EXECUTED and 2 BLOCKED. The static screen inventory has 211 entries. Remaining gaps include individual UI actions, transport failure cases, repeat idle behavior, clinical configuration, actual ARM devices, live Redis and provider and release approvals. TEST ONLY. Production remains BLOCKED. No change to the migration head or to the eight storage junctions. Preserve both Webpack caches.

### 20 Dec 2026 18:28 | NATIVE-ACCEPTANCE-001

Source export verified at `D:\AarogenDev\hp-local\AAROGEN-NATIVE-ACCEPTANCE-001-source.zip` and `.zip.sha256`. 1,651 entries, 6,690,871 bytes, SHA-256 `6EACA949B69073F1A5875EF9A291D0AB82369D8A8A8F62A01362B08A63F98C7A`. All three export exclusion tests, exporter, CRC, source safety and high-confidence secret pattern checks, six report comparisons, 19 representative source/checkpoint comparisons and sidecar re-read passed with exit 0. This digest entry is intentionally outside the archive. Free space at export was 57.34 GiB on C and 98.36 GiB on D. Overall PARTIAL. Production BLOCKED. See the six reports linked at the top.
