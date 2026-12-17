# AAROGEN — CORE-CLOSURE-001 Defect Register

| Defect / Finding | Source Location | Reproduction / Evidence | Applied Remediation | Regression Test & Result | Remaining Risk |
|---|---|---|---|---|---|
| **D-01:** Invoice-level payment capture lacked shared lock & balance revalidation | `backend/app/services/finance_service.py` (`record_captured_payment`) | Concurrent/duplicate payment orders could exceed invoice due | Added `pg_advisory_xact_lock(hashtextextended(invoice_id::text, 0))` + remaining balance check; excess external captures log to `finance_reconciliation_exceptions` (`0032_core_closure_001`) | `test_invoice_concurrency_idempotency_and_reconciliation_exception` (**PASS**, `--backend-integration`: `51 passed, 1 skipped`) | Manual `billing.py` vs online concurrency shares advisory lock keyspace; live gateway unverified |
| **D-02:** Payment/refund idempotency not bound to invoice & actor | `backend/app/api/v1/finance.py:159-170, 431-443` | Reusing `idempotency_key` on a 2nd invoice of same amount returned 1st order | Bound check to `(tenant_id, invoice_id, created_by/requested_by, amount_minor)` -> `409` on mismatch | `test_invoice_concurrency_idempotency_and_reconciliation_exception` (**PASS**) | None in sandbox |
| **D-03:** Synthetic webhook fell back to `SECRET_KEY` & synthetic routes open outside `testing` | `backend/app/api/v1/finance.py:317`, `finance_gateway.py` | `PROVIDER_CALLBACK_SIGNING_SECRET or settings.SECRET_KEY` fallback | Added `_require_isolated_testing()` (`404` outside `testing`) + `get_synthetic_webhook_secret()` ephemeral secret (never `SECRET_KEY`) | `test_synthetic_routes_blocked_and_no_secret_key_fallback` (**PASS**) | Live payment gateway onboarding `BLOCKED` |
| **D-04:** Financial routes lacked branch-scope check | `backend/app/api/v1/finance.py` (`list_ledger_entries`), `0032_core_closure_001.py` | Only `laboratory_id` checked | Added `branch_id` columns in `0032` + `_enforce_branch_scope` verifying `branch_sandbox.branch_memberships` | Migration `0032` + `test_backend_integration_001` (**PASS**) | Full branch-level financial E2E across all billing endpoints partial |
| **D-05:** Premature refund approval allowed directly from `REQUESTED` | `backend/app/services/finance_service.py:242` | `/approve` succeeded without `/review` | Enforced `status in {'UNDER_REVIEW', 'APPROVED'}` (`409` from `REQUESTED`) | `test_finance_001.py` premature `409` check (**PASS**) | Step-up MFA enforcement on refund approval relies on session MFA |
| **D-06:** `AdminPortal.tsx` rendered raw `JSON.stringify(row)` with no actions | `frontend-vite/src/pages/admin/AdminPortal.tsx:145` | Static read + Playwright inspect | Replaced with structured tables/cards, search, pagination & interactive decision buttons | `run_admin001_chromium.py` (`CHROMIUM_ADMIN001_E2E_PASS` + `DB_STATE_VERIFIED=PASS`) + `vite build` (**PASS**) | None in sandbox |
| **D-07:** Admin submission ownership, stale state transitions, support role spoofing & admin self-protection gaps | `backend/app/api/v1/admin.py:146-463` | Any user could submit lab app or spoof `DOCTOR` support role | Enforced `LAB_ADMIN` ownership, state-machine transition map, doctor self-submission check, derived support role + `/support/my-tickets`, `SECURITY_OPERATIONS` check for platform admin changes | `test_admin_ownership_transitions_support_role_and_durable_callback` (**PASS**) | None in sandbox |
| **D-08:** Duplicate `cap_drop` YAML key & PG 16 mismatch in prod Compose | `infrastructure/docker/docker-compose.yml:42-45` | `cap_drop: [ALL]` duplicated | Removed duplicate `cap_drop`, aligned `postgres:18.4-alpine`, added strict `_StrictSafeLoader` in `staging_preflight.py` | `staging_preflight.py --allow-testing` (`yaml_strict=PASS`) | Docker Engine `BLOCKED` locally |
| **D-09:** Staging `integration.py` lacked finance & admin routes | `backend/app/integration.py:44-48` | `services["api"] = booking()` omitted `/finance` & `/admin` | Mounted `finance_api.router` and `admin_api.router` onto `booking_app` in `integration.py`, updated to `0032_core_closure_001` | `test_core_closure_001` + `integration_migrate` (**PASS**) | Production router isolation preserved |
| **D-10:** `/api/v1/metrics` publicly exposed & process-local `CallbackReplayGuard` | `backend/app/api/v1/health.py`, `nginx.staging.conf`, `provider_callbacks.py` | Unauthenticated `/metrics` + in-memory `_seen` dict | Restricted `/metrics` to loopback/testing (`403` otherwise) + Nginx `allow 127.0.0.1; deny all;`; added DB-backed `verify_and_record_durable_callback` (`provider_callback_nonces`) | `test_admin_ownership_transitions_support_role_and_durable_callback` (**PASS**) | Live external callbacks `BLOCKED` |
| **D-11:** Android `finance_screen.dart` lacked attempt-key stability & account-switch cleanup | `apps/android/lib/features/patient/finance_screen.dart` | Key regenerated per tap; state retained across widget reuse | Added `_attemptKeys`, `didUpdateWidget` cleanup, `VerifiedReceipt` refund/net fields | `flutter analyze` (`0` issues), `flutter test` (`82 passed, 2 skipped`) | Interactive emulator checkout UI & physical device `NOT EXECUTED` |
| **D-12:** Desktop `operations.tsx` UUID-only UX & native GUI click-through gap | `apps/desktop/src/operations.tsx` | Forms require UUID strings | Preserved `0.4.1` IPC (`9/9` Rust tests, `0` Clippy warnings) | `cargo test --offline` (`9 passed`), `vitest` (`5 passed`) | Interactive installed EXE GUI click-through `NOT EXECUTED` (`PARTIAL`) |

---

## CORE-CLOSURE-001-FIX Release-Gate Verdicts (17 December 2026)

| Gate / Area | Verdict | Evidence / Limitation |
|---|---|---|
| **Financial Concurrency** | **VERIFIED** | Shared `pg_advisory_xact_lock` across `billing.py` & `finance_service.py`; concurrent manual vs synthetic capture & `finance_reconciliation_exceptions` verified (`--backend-integration`: `55 passed, 1 skipped`) |
| **Branch Isolation** | **VERIFIED** | Migration `0033_core_closure_001_fix` backfills `branch_id` from `booking_sandbox.bookings.site`; `_resolve_authorized_branches` isolates `BRANCH_ADMIN` / `RECEPTIONIST` per active branch and denies unattributed `NULL` historical records |
| **Ledger Integrity** | **VERIFIED** | `trg_finance_ledger_balanced` (`DEFERRABLE INITIALLY DEFERRED`) & `trg_finance_ledger_immutable` triggers verified; manual payments & settlement fees/clearing post balanced journals |
| **Refund Governance** | **VERIFIED** | Dedicated `OWNER`/`LAB_ADMIN` approval + `assurance()` 15-min MFA check (`X-Aarogen-Step-Up: required`), self-review/self-approval denial, branch isolation verified |
| **Synthetic Route Exclusion** | **VERIFIED** | `_require_isolated_testing()` (`404` outside `testing`); `get_synthetic_webhook_secret()` uses shared testing-only ephemeral secret (never `SECRET_KEY`) |
| **Durable Callbacks** | **VERIFIED** | `verify_and_record_durable_callback` & `synthetic_payment_webhook` distinguish identical retries from `REPLAY_PAYLOAD_CONFLICT` (`409`) |
| **Android Financial Implementation** | **VERIFIED** | `finance_screen.dart` (`0.10.3+15`): payment history, server-authoritative recovery, controlled `CAPTURED`/`PENDING`/`FAILED`, refund request & history, EN/HI localization; `flutter analyze` `0`, `flutter test` (`finance001_test` PASS), universal + split-ABI APKs built |
| **Actual Android UI Acceptance** | **NOT EXECUTED** | Live emulator/physical-device interactive finance click-through not executed in this run |
| **Windows Financial Implementation** | **VERIFIED** | `commands.rs` & `operations.tsx` (`0.4.2`): searchable invoices, payment selection, inline refund review/approval, settlement & reconciliation resolution (zero manual UUID entry); `9/9` Rust tests, Clippy `0`, Vitest `5/5`, `.exe` + `-setup.exe` built |
| **Actual Windows GUI Acceptance** | **NOT EXECUTED** | Interactive installed Windows EXE GUI click-through not executed in this run |
| **Web Financial Acceptance** | **VERIFIED** | `PatientBillingPage.tsx` & `LabFinancePage.tsx` upgraded & verified (`69/69` Vitest, `vite build`, `run_production001_workload_and_e2e.py` `CROSS_PLATFORM_FINANCE_E2E=PASS`) |
| **Admin Functionality & Authorization** | **VERIFIED** | `0033` `trg_admin_audit_immutable`, `revoked_by`, `admin_branch_verifications`; `admin.py` + `AdminPortal.tsx` branch verification, capability grants/revocation, session revocation, `/privacy/my-requests` |
| **Actual Admin Browser Acceptance** | **VERIFIED** | `run_admin001_chromium.py`: `CHROMIUM_ADMIN001_E2E_PASS` + `CHROMIUM_ADMIN001_DB_STATE_VERIFIED=PASS` |
| **Staging Routing & Metrics Security** | **VERIFIED** | `integration.py` at `0033_core_closure_001_fix`; `test_tls_edge` PASS; `/api/v1/metrics` rejects non-loopback `X-Forwarded-For`/`X-Real-IP` (`403`) |
| **Provider Implementation** | **VERIFIED WITH LIMITATIONS** | `FcmHttpTransport` interface & testing transport verified; live FCM/SMS/SMTP/payment providers `BLOCKED` |
| **Backup & Restore** | **VERIFIED** | `run_production001_workload_and_e2e.py`: `BACKUP_RESTORE=PASS` (`backup_s=0.60s`, `restore_s=2.37s`, `unbalanced=0`, `resolved_settle=1`, `refunds=1`, `audits=12`) |
| **Docker, Redis & Physical Acceptance** | **BLOCKED / NOT EXECUTED** | Docker Engine, WSL, live `redis-server`, and physical devices remain `BLOCKED / NOT EXECUTED` |
| **Production Readiness** | **BLOCKED** | Production remains `BLOCKED` pending external provider onboarding, container runtime, and formal approvals |

## Staging Route Ownership Matrix (`integration.py` vs `main.py`)
| Namespace / Prefix | Owner (`integration.py` Staging) | Owner (`main.py` App) | Production Availability |
|---|---|---|---|
| `/api/v1/health`, `/api/v1/ready` | Root `integration.py` (`health` router) | `api_router` | Public (Health/Readiness) |
| `/api/v1/metrics` | Root `integration.py` (loopback/testing gated; Nginx `deny all`) | `api_router` (loopback/testing gated) | Private Ops Network Only |
| `/api/v1/auth/*`, `/laboratories/*`, `/patients/*`, `/doctors/*` | `services["api"]` (`booking_app`) | `api_router` | Production Ready (subject to deployment) |
| `/api/v1/finance/*` (excl. `/verify`, `/webhooks/synthetic`) | `services["api"]` (`booking_app` + `finance_api.router`) | `api_router` | Sandbox/Approved Staging (Live Gateway `BLOCKED`) |
| `/api/v1/finance/payment-orders/*/verify`, `/webhooks/synthetic` | `services["api"]` (`ENVIRONMENT == "testing"` only) | Blocked (`404` outside `testing`) | **BLOCKED / Excluded from Production** |
| `/api/v1/admin/*` | `services["api"]` (`booking_app` + `admin_api.router`, MFA + grants) | `api_router` | Protected Admin (MFA-gated) |
| `/api/v1/lab-booking/*` | `services["api"]` (`booking_app`) | Excluded from `main.py` | **TEST ONLY Sandbox** (requires production policy/migration) |
| `/sandbox/laboratories/*` | `services["sandbox"]` (`branch_sandbox`) | Excluded from `main.py` | **TEST ONLY Sandbox** (requires BRANCH-003 activation) |
| `/phr/patients/*` | `services["phr"]` (`phr_sandbox` + VAULT-002) | Excluded from `main.py` | **TEST ONLY Sandbox** (requires S3/KMS onboarding) |

## Production Feature Register (Sandbox-Only Features)
1. **Booking Sandbox (`backend/app/booking/`):** Isolated `booking_sandbox` schema, `integration.py` owner, **NOT** mounted in `main.py`; requires clinical capacity policy & production migration before activation.
2. **Branch Sandbox (`backend/app/branch_sandbox/`):** Isolated `branch_sandbox` schema & RLS, `integration.py` owner, **NOT** mounted in `main.py`; requires BRANCH-003 production cutover approval.
3. **PHR & Vault Sandbox (`backend/app/phr/`):** Isolated `phr_sandbox` schema, `integration.py` owner, **NOT** mounted in `main.py`; requires private S3 bucket, KMS, and AV sidecar.
4. **Gateway Simulator (`lab-gateway/` + `gateway_test`):** Synthetic ASTM/HL7 queue & `0029_gateway_002`; physical analyzer/scanner/printer integration **BLOCKED**.
5. **Mobile Notification Outbox (`mobile_notice`):** `0028_android_006` + `integration_worker.py`; live FCM/SMS/SMTP transport **BLOCKED**.

