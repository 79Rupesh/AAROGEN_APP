# AAROGEN — Laboratory Portal Repository Audit (`LABORATORY_PORTAL_AUDIT.md`)

**Audit Date:** 2026-12-02  
**Frontend Directory:** `medconnect-india/frontend`  
**Framework & Versions:** Next.js `15.1.7` (App Router), React `19.0.0`, TypeScript `5.7.3`, Tailwind CSS `3.4.17`.

---

## 1. Existing Laboratory Portal Components & Routes

1. **Existing Role Dashboard Routes:**
   - `/dashboard/lab-admin` (`src/app/dashboard/lab-admin/page.tsx`) — uses `LabPortalShell` with 16 internal tabs.
   - `/dashboard/receptionist` (`src/app/dashboard/receptionist/page.tsx`) — uses `LabPortalShell` with 8 internal tabs.
   - `/dashboard/technician` (`src/app/dashboard/technician/page.tsx`) — uses `LabPortalShell` with 9 internal tabs.
   - `/dashboard/pathologist` (`src/app/dashboard/pathologist/page.tsx`) — uses `LabPortalShell` with 8 internal tabs.
   - `/lab` (`src/app/lab/page.tsx`) — 686-line legacy workbench with hardcoded demo QC/bench items alongside real `/resources` and `/reagents` calls.
2. **Existing Shared Lab Components & Services:**
   - `src/components/LabPortalShell.tsx` (547 lines): Role-protected via `ProtectedRoute`, loads `/patients/{labId}/patients`, `/laboratories/{labId}/catalog`, `/laboratories/{labId}/reagents`, `/laboratories/{labId}/resources`, `/laboratories/{labId}/qc/lots`, plus patient lookup/registration and order creation.
   - `src/features/laboratory/services/laboratory.service.ts`: Live count helper `getLaboratoryMetrics(laboratoryId)`.
   - `src/lib/api/endpoints.ts`: Defines `laboratories.list`, `catalog`, `patients`, `reagents`, `resources`, `qcLots`.

---

## 2. Backend Laboratory APIs Available (Read-Only Audit)

- **Laboratories & Staff (`backend/app/api/v1/laboratories.py`):**
  - `GET /laboratories`, `POST /laboratories`
  - `GET /laboratories/{lab_id}/members`, `POST /laboratories/{lab_id}/members`, `PATCH /laboratories/{lab_id}/members/{user_id}`
- **Patients (`backend/app/api/v1/patients.py`):**
  - `GET /patients/{lab_id}/patients`, `POST /patients/{lab_id}/patients`, `GET /patients/{lab_id}/patients/{patient_id}`, `POST /patients/lookup`, `POST /patients/qr/resolve`
- **Diagnostics (`backend/app/api/v1/diagnostics.py`):**
  - `GET /laboratories/{lab_id}/catalog`, `POST /laboratories/{lab_id}/catalog`
  - `POST /laboratories/{lab_id}/orders`
  - `POST /laboratories/{lab_id}/samples/{barcode}/collect`
  - `POST /laboratories/{lab_id}/results/ingest`
  - `POST /laboratories/{lab_id}/results/review`
  - `POST /laboratories/{lab_id}/results/verify`
  - `POST /laboratories/{lab_id}/reports/sign`
  - `POST /laboratories/{lab_id}/signing-keys/enroll`, `POST /laboratories/{lab_id}/signing-keys/{key_id}/revoke`
- **Inventory, QC, Resources:**
  - `GET / POST /laboratories/{lab_id}/reagents`, `POST /laboratories/{lab_id}/reagents/{id}/lots`, `POST /laboratories/{lab_id}/reagents/consume`
  - `GET / POST /laboratories/{lab_id}/qc/lots`, `POST /laboratories/{lab_id}/qc/runs`, `GET /laboratories/{lab_id}/qc/lots/{id}/runs`
  - `GET / POST /laboratories/{lab_id}/resources`, `GET /laboratories/{lab_id}/resources/{id}`

---

## 3. Gaps & Missing Backend Endpoints

- **No dedicated list endpoints** for `/laboratories/{lab_id}/orders`, `/samples`, `/results`, `/reports`, `/audit-logs`, `/branches`, `/packages`, `/departments`, `/worklists`, or `/billing`.
- **Route Architecture:** All 4 laboratory roles currently use single-page tab shells (`LabPortalShell.tsx`) rather than dedicated App Router sub-routes (`/dashboard/lab-admin/*`, `/dashboard/receptionist/*`, `/dashboard/technician/*`, `/dashboard/pathologist/*`).
- **Role-Specific Security & Tenant Isolation:** `ProtectedRoute` enforces `requiredRole` (`LAB_ADMIN`, `RECEPTIONIST`, `TECHNICIAN`, `PATHOLOGIST`), while backend RLS + `get_current_user` enforce tenant isolation.

---

## 4. Plan

1. Preserve existing routes (`/dashboard/lab-admin`, `/dashboard/receptionist`, `/dashboard/technician`, `/dashboard/pathologist`, `/lab`) and `LabPortalShell.tsx` compatibility.
2. Build `src/features/laboratory/` modular services, types, hooks, and reusable role-aware components (`LabModuleHeader`, `LabActionWorkspace`, `LabDashboardView`, `LabCatalogManager`, `LabStaffManager`, `LabInventoryManager`, `LabQcManager`, `LabResourcesManager`, `LabReceptionistIntake`, `LabTechnicianWorkbench`, `LabPathologistReview`, etc.).
3. Add dedicated App Router sub-routes for all 4 roles while keeping each role strictly isolated to its permitted routes and actions.
4. Update `src/lib/navigation.ts` and `src/lib/api/endpoints.ts` cleanly.
