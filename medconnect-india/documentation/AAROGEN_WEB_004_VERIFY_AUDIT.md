# AAROGEN — WEB-004-VERIFY Independent Audit

**Audit Date:** 2026-12-09  
**Verdict:** **VERIFIED WITH LIMITATIONS**

## 1. Confirmed & Fixed API Contract Defects
By independently inspecting `diagnostics.py`, `billing.py`, and `qc.py` against `frontend-vite/src/pages/lab/`, 6 integration mismatches were identified and fixed:
1. **`POST /{id}/results/review` (`TechnicianDashboardPage.tsx`):** Fixed `{ result_id }` -> `{ result_ids: [resultId] }` (`ResultReviewRequest`).
2. **`POST /{id}/qc/runs` (`TechnicianDashboardPage.tsx`):** Fixed `{ measured_value }` -> `{ observed_value }` (`QCRunCreate`).
3. **`POST /{id}/results/verify` (`PathologistDashboardPage.tsx`):** Fixed `{ result_id }` -> `{ result_ids: [resultId] }` (`ResultVerifyRequest`).
4. **`GET /{id}/orders/{orderId}/recipient` (`PathologistDashboardPage.tsx`):** Fixed destructuring `{ recipient_public_key }` -> `{ public_key }`.
5. **`GET /{id}/orders/{orderId}/verified-pdf` (`PathologistDashboardPage.tsx`):** Fixed JSON `{ pdf_b64 }` expectation to binary `application/pdf` (`await pdfRes.arrayBuffer()`).
6. **`POST /billing/invoices/{id}/payments` (`ReceptionistDashboardPage.tsx`) & `GET /billing` (`BranchAdminDashboardPage.tsx`, `ReceptionistDashboardPage.tsx`):** Fixed payment payload to `{ request_id, amount, mode }` (`ReceivePayment`) and aligned invoice rendering with `total`, `paid`, `due`, `cancellation_reason`.

## 2. Backend & Infrastructure Limitations
- **`run_parity.py --branch-review` Blocked on Alembic Lineage:** `alembic upgrade head` exited `1` with `KeyError: '0010_doctor_keys_and_reencrypted_capsules'` due to `0011_sync_model_columns` outside the 19-revision lineage (`run_parity.py --vault002` targets the verified 19-revision head and passed `98/98`).
- **`BRANCH-002` & `PHR-001`/`VAULT-002` Sandbox Boundaries:** Branch CRUD, ownership transfers, branch-scoped voids, and `/phr/*` remain unmounted in `router.py`.
