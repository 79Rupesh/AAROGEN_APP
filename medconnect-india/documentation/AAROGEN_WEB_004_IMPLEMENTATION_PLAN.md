# AAROGEN — WEB-004 Implementation Plan

## 1. Navigation & Role Routing (`frontend-vite/src/lib/auth/navigation.ts` & `LabPortal.tsx`)
- Render role-specific default dashboards on `/lab` based on active `LaboratoryMembership.role`:
  1. `LAB_ADMIN` -> `LabOwnerDashboardPage`
  2. `BRANCH_ADMIN` -> `BranchAdminDashboardPage`
  3. `RECEPTIONIST` -> `ReceptionistDashboardPage`
  4. `TECHNICIAN` / `PHLEBOTOMIST` -> `TechnicianDashboardPage`
  5. `PATHOLOGIST` -> `PathologistDashboardPage`
- Enforce route-level `LabRoleGuard` so unauthorized lab roles cannot access privileged routes (with backend remaining authoritative).

## 2. Shared Data & Endpoints (`endpoints.ts`, `types.ts`)
- Add all mounted FastAPI laboratory endpoints (`dashboardSummary`, `catalogProfiles`, `updateCatalogRate`, `receiveSample`, `rejectSample`, `samples`, `worklist`, `orderRecipient`, `orderEntry`, `clearResultDraft`, `verifiedPdf`, `enrollSigningKey`, `revokeSigningKey`, `billing`, `createInvoice`, `recordPayment`, `cancelInvoice`, `collections`, `expenses`, `releasedReports`, `criticalAlerts`, `acknowledgeAlert`, `operations`, `reagentLots`, `consumeReagent`, `qcLotRuns`).
- Remove calls to non-existent `GET /laboratories/{id}/orders`.

## 3. Five Distinct Role Experiences (`frontend-vite/src/pages/lab/`)
- `LabOwnerDashboardPage.tsx` + `LabGovernancePage.tsx` (Overview, small-cell suppressed aggregates, Staff/Members, Catalog & Packages, Billing/Collections/Expenses, Operations Audit, `BRANCH-002` site/ownership disclosure).
- `BranchAdminDashboardPage.tsx` (Assigned branch boundary, Staff/Worklist/QC/Reports views, Unpaid-only Invoice Void with mandatory reason + `409` paid protection, `BRANCH-002` sandbox boundary notice).
- `ReceptionistDashboardPage.tsx` (Fast operational desk: Phone Lookup `POST /patients/lookup`, QR Resolve `POST /patients/qr/resolve`, Lab Patient Registration `POST /patients/{id}/patients`, Order Placement, Invoice & Payment Recording, Sample Collection & Receipt Print).
- `TechnicianDashboardPage.tsx` (Sample Worklist: Pending/Received/Processing/Rejected counts, Collect/Receive/Reject sample actions, Analyzer & Bench Result Entry/Ingest, Tech Review submit to Pathologist, QC Lots & Westgard Runs).
- `PathologistDashboardPage.tsx` (Clinical Review Worklist, Test Parameters & Reference Ranges, Delta/Critical Alerts acknowledgement, Verify Results, Ed25519 Signing Key Enrollment/Revocation, Encrypt + Ed25519 Sign & Release / Amend Report).

## 4. Verification Plan
- Add `web004LabPortal.test.tsx` (role dashboards & workflows) and `web004Security.test.tsx` (cross-role rejection, inactive membership, branch/cross-lab isolation, paid invoice void `409`, unauthorized signing/release, revoked session `401`).
- Run `npm run typecheck`, `npm run lint`, `npm run build`, `npm test`, Next.js `tsc --noEmit` + `lint`, `run_parity.py --vault002` + `test_lab_billing.py` / `test_branch_002_sandbox.py`, and Playwright desktop/tablet/mobile viewport checks.
