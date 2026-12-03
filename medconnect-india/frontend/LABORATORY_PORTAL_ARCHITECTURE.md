# AAROGEN — Laboratory Portal Architecture (`LABORATORY_PORTAL_ARCHITECTURE.md`)

## 1. Unified Multi-Role Architecture

The AAROGEN Laboratory Portal supports 4 distinct roles inside one shared, tenant-isolated feature module (`src/features/laboratory/`):

1. **Lab Admin (`/dashboard/lab-admin/*`):** Operations overview, staff management (`GET/POST/PATCH /members`), test catalog (`GET/POST /catalog`), equipment/resources (`GET/POST /resources`), reagents/inventory (`GET/POST /reagents`), Westgard QC (`GET/POST /qc/lots`), patient roster (`GET /patients/{labId}/patients`), order intake, and honest `UnavailableBanner` boundaries for Phase 6 billing/analytics/branches/packages.
2. **Receptionist (`/dashboard/receptionist/*`):** Front-desk overview, patient search (`POST /patients/lookup`), patient registration (`POST /patients/{labId}/patients`), test selection (`GET /catalog`), order creation (`POST /orders`), sample collection & barcode recording (`POST /samples/{barcode}/collect`), and honest `UnavailableBanner` boundaries for billing/receipts/appointments.
3. **Technician (`/dashboard/technician/*`):** Technician overview, barcode sample receiving/verification (`POST /samples/{barcode}/collect`), result entry (`POST /results/ingest`), analyzer/equipment info (`GET /resources`), Westgard QC (`GET/POST /qc/lots`, `POST /qc/runs`), and strict restriction preventing report approval or digital signing.
4. **Pathologist (`/dashboard/pathologist/*`):** Pathologist overview, result review & return (`POST /results/review`), result verification (`POST /results/verify`), Ed25519 digital report signing (`POST /reports/sign`), signing key enrollment/revocation (`POST /signing-keys/enroll`, `POST /signing-keys/{id}/revoke`), and Westgard QC review.

## 2. Preserved Routes & Security

- All existing entry routes (`/dashboard/lab-admin`, `/dashboard/receptionist`, `/dashboard/technician`, `/dashboard/pathologist`, `/lab`) remain intact.
- Role-specific `layout.tsx` files enforce `ProtectedRoute requiredRole="..."` for each role.
- All API calls include `credentials: "include"` and `X-CSRF-Token` via `apiFetch`.
