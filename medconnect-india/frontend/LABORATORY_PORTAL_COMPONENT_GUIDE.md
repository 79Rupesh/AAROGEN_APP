# AAROGEN — Laboratory Portal Component Guide (`LABORATORY_PORTAL_COMPONENT_GUIDE.md`)

- `src/features/laboratory/shared/LabModuleHeader.tsx`: Breadcrumbs, active tenant badge, title, subtitle, and actions.
- `src/features/laboratory/shared/LabRoleDashboardView.tsx`: Unified role dashboard hero banner, 4 live tenant KPIs, and role-specific quick actions.
- `src/features/laboratory/shared/LabCatalogView.tsx`: Searchable/filterable test catalog + Lab Admin test creation form.
- `src/features/laboratory/shared/LabPatientsView.tsx`: Blind-index phone lookup, duplicate-safe patient registration, and tenant MRN table.
- `src/features/laboratory/shared/LabInventoryResourcesQcView.tsx`: `LabInventoryView`, `LabResourcesView`, and `LabQcView`.
- `src/features/laboratory/shared/LabRoleUnavailableView.tsx`: Standardized `UnavailableBanner` + `EmptyState` for unimplemented backend modules.
- `src/features/laboratory/admin/LabStaffView.tsx`: Tenant staff memberships table (`GET /laboratories/{id}/members`).
- `src/features/laboratory/receptionist/LabOrderCreateView.tsx`: Order creation (`POST /orders`) + barcode sample collection (`POST /samples/{barcode}/collect`).
- `src/features/laboratory/technician/LabTechnicianWorkflowView.tsx`: Sample receiving/verification + result ingestion (`POST /results/ingest`).
- `src/features/laboratory/pathologist/LabPathologistWorkflowView.tsx`: Result verification (`POST /results/verify`) + Ed25519 digital signing (`POST /reports/sign`).
