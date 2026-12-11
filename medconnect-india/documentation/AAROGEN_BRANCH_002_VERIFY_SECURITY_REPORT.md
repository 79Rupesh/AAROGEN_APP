# AAROGEN BRANCH-002-VERIFY — Security Report

**Verification Date:** 2026-12-08  
**PostgreSQL Version & Sandbox Target:** PostgreSQL 18.4 (`127.0.0.1:5433/medconnect_db`, isolated schema `branch_sandbox`)  
**Application Role:** `medconnect_app_user` (`rolsuper=False`, `rolbypassrls=False`)

## Executive Summary
The isolated `BRANCH-002` sandbox implementation (`backend/app/branch_sandbox/`) was independently verified against `BRANCH-001` D1–D8 and the D5 invoice-void clarification. All `5` BRANCH-002 sandbox test suites + `4` existing branch/RLS tests (**9/9**) passed, `ruff` passed, and `mypy` passed (`0` errors).

## Security Controls Verified
- **D1 Ownership:** Self-nomination blocked (`403`); duplicate active owner blocked (`409`); standard transfer requires incoming acceptance + independent reviewer; outgoing-owner-unavailable recovery requires two distinct independent platform reviewers (`403` on same reviewer).
- **D2 Branch Management:** Unverified sites cannot be activated (`409`); activation requires named accountable admin; unauthorized activation blocked (`403`); owner operations summary enforces `< 5` small-cell suppression.
- **D3 Staff Assignments:** Explicit branch assignment required; Branch Admin cannot appoint `BRANCH_ADMIN` (`403`); unassigned branch / cross-lab worklist requests denied (`403`); revoked assignment immediately blocks subsequent requests on the same session (`403`).
- **D4 Pathologist:** Temporary appointments exceeding 7 days (`422`) and remote signing (`workstation_attested=False`, `403`) are blocked; active personal signing key required; key revocation & rotation and expired assignments block signing (`403`); wrong-branch signing denied (`403`).
- **D5 Handoff & Invoice Voiding:** Cross-lab handoff denied (`403`); same-lab handoff requires receiving acknowledgement; Receptionist receives payments (`PARTIALLY_PAID`/`PAID`); Branch Admin voids **only** `UNPAID` (`paid_amount == 0`) invoices on their explicitly assigned branch with mandatory reason (`>= 5` chars) and atomic `INVOICE_VOIDED` audit; paid/partially paid (`409`), cross-branch (`403`), and refunds/settlements (`403`) are rejected.
- **D6 Legacy Ownership:** `LEGACY_UNASSIGNED` remains restricted until two distinct reviewers approve (`403` on same reviewer).
- **D7 Enforcement & Audit:** 5-minute step-up freshness enforced (`403` on stale step-up); idempotency keys prevent duplicate audit events; durable denial logs persist independently of rejected mutations.

## Remaining Risks (Before `AUTH-004` / Production)
1. Sandbox uses header-injected `SandboxActor` (`x-sandbox-user-id`) for isolated testing rather than production FastAPI JWT/HttpOnly cookie session + CSRF extraction.
2. `owner_tenures`, `ownership_transfers`, `branch_audit_events`, `branch_denial_logs`, and `idempotency_records` in `branch_sandbox` do not yet have `FORCE ROW LEVEL SECURITY` enabled (RLS is enforced on the `10` core branch/clinical/invoice `RLS_TABLES`).
3. Indirect differencing across overlapping date/filter queries in `operations/summary` is not yet exercised beyond `< 5` cell suppression.
4. **4 unrelated existing non-BRANCH-002 tests** (`test_clinical_core.py`, `test_lab_billing.py`, `test_numeric_health_id.py`, `test_portal_handoff.py`) failed on `test_pgdata` (`5433`) due to missing `clinical_entries` table (`0011..0019` production migrations intentionally untouched).

## Verdict
**Ready for `AUTH-004` design/integration review**, provided `AUTH-004` binds `SandboxActor` to production `get_current_user` + CSRF + step-up claims and enables RLS on all remaining governance/audit tables before production activation.
