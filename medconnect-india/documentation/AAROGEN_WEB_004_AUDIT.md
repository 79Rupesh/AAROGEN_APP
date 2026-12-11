# AAROGEN — WEB-004 Laboratory Portal Audit

**Milestone:** `WEB-004 — Complete Laboratory Portal Development`  
**Audit Date:** 2026-12-09

## 1. Existing Frontend State (`frontend-vite/src/pages/lab/LabPortal.tsx`)
- Contained a single 334-line stub (`LabDashboardView`, `LabCatalogView`, `LabPlaceholderView` for all other routes).
- Called `GET /api/v1/laboratories/{id}/orders`, which does **not** exist in `backend/app/api/v1/diagnostics.py` (`diagnostics.py` exposes `POST /{id}/orders`, `GET /{id}/samples`, `GET /{id}/worklist`).
- Had no role-tailored dashboards or workflows for `LAB_ADMIN`, `BRANCH_ADMIN`, `RECEPTIONIST`, `TECHNICIAN`, and `PATHOLOGIST`.

## 2. Actual Mounted Backend Laboratory APIs (`backend/app/api/v1/router.py`)
- **Laboratories & Staff (`laboratories.py`):** `GET /{id}/dashboard-summary`, `GET /laboratories`, `POST /laboratories`, `GET /{id}/members`, `POST /{id}/members`, `PATCH /{id}/members/{user_id}`.
- **Patients & Intake (`patients.py`):** `POST /patients/lookup` (phone blind-index, `is_lab_staff`), `POST /patients/qr/resolve` (`is_lab_staff`), `POST /patients/{id}/patients`, `GET /patients/{id}/patients`.
- **Diagnostics (`diagnostics.py`):** `GET/POST /{id}/catalog`, `POST /{id}/catalog/profiles`, `PATCH /{id}/catalog/{item_id}`, `POST /{id}/orders`, `POST /{id}/samples/{barcode}/collect|receive|reject`, `GET /{id}/samples`, `GET /{id}/worklist`, `POST /{id}/results/ingest|review|verify`, `GET /{id}/orders/{order_id}/recipient|entry|verified-pdf`, `POST /{id}/results/{result_id}/clear-draft`, `POST /{id}/reports/sign`, `POST /{id}/signing-keys/enroll`, `POST /{id}/signing-keys/{key_id}/revoke`.
- **Billing & Operations (`billing.py`):** `GET /laboratories/{id}/billing`, `POST /laboratories/{id}/billing/invoices`, `POST /laboratories/{id}/billing/invoices/{invoice_id}/payments`, `POST /laboratories/{id}/billing/invoices/{invoice_id}/cancel`, `GET /laboratories/{id}/billing/collections`, `GET/POST /laboratories/{id}/billing/expenses`, `GET /laboratories/{id}/released-reports`, `GET /laboratories/{id}/critical-alerts`, `POST /laboratories/{id}/critical-alerts/{alert_id}/acknowledge`, `GET /laboratories/{id}/operations?day=YYYY-MM-DD`.
- **Inventory, Resources & QC (`inventory.py`, `resources.py`, `qc.py`):** `GET/POST /{id}/reagents`, `POST /{id}/reagents/{reagent_id}/lots`, `POST /{id}/reagents/consume`, `GET/POST /{id}/resources`, `GET/POST /{id}/qc/lots`, `POST /{id}/qc/runs`, `GET /{id}/qc/lots/{qc_lot_id}/runs`.

## 3. Sandbox-Only & Missing Backend Capabilities
- **`BRANCH-002` (`backend/app/branch_sandbox/`):** Branch CRUD, site verification, branch activation, ownership transfers, branch-scoped staff/pathologist assignments, 7-day temporary pathologist limits, and branch-scoped invoice voiding are **sandbox-only** and intentionally NOT mounted in `router.py`. Production `LaboratoryRole` has `LAB_ADMIN`, `PATHOLOGIST`, `PHLEBOTOMIST`, `TECHNICIAN`, `RECEPTIONIST` (`BRANCH_ADMIN` is supported in UI navigation/boundaries with explicit `BRANCH-002` sandbox disclosure).
- **Small-Cell Suppression (<5 patients):** Aggregate dashboards must never expose individual patient identities or groups `< 5` patients.
- **Unmounted PHR/VAULT:** `/phr/*` remains unmounted in `router.py`.
