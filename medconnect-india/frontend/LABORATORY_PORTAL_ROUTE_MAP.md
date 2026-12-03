# AAROGEN — Laboratory Portal Route Map (`LABORATORY_PORTAL_ROUTE_MAP.md`)

## Lab Admin (`/dashboard/lab-admin/*` — `requiredRole="LAB_ADMIN"`)
- `/dashboard/lab-admin` — `LabRoleDashboardView`
- `/dashboard/lab-admin/patients` — `LabPatientsView`
- `/dashboard/lab-admin/tests` — `LabCatalogView` (`canEdit`)
- `/dashboard/lab-admin/orders` — `LabOrderCreateView`
- `/dashboard/lab-admin/samples` — `LabRoleUnavailableView`
- `/dashboard/lab-admin/staff` — `LabStaffView`
- `/dashboard/lab-admin/equipment` — `LabResourcesView`
- `/dashboard/lab-admin/inventory` — `LabInventoryView`
- `/dashboard/lab-admin/quality-control` — `LabQcView`
- `/dashboard/lab-admin/profile` — `LabRoleUnavailableView`
- `/dashboard/lab-admin/billing` — `LabRoleUnavailableView`

## Receptionist (`/dashboard/receptionist/*` — `requiredRole="RECEPTIONIST"`)
- `/dashboard/receptionist` — `LabRoleDashboardView`
- `/dashboard/receptionist/patients` — `LabPatientsView` (`showLookup`)
- `/dashboard/receptionist/patient-registration` — `LabPatientsView` (`showLookup`, `showRegistration`)
- `/dashboard/receptionist/test-selection` — `LabCatalogView` (read-only)
- `/dashboard/receptionist/orders/create` — `LabOrderCreateView`
- `/dashboard/receptionist/sample-collection` — `LabOrderCreateView`
- `/dashboard/receptionist/billing` — `LabRoleUnavailableView`
- `/dashboard/receptionist/notifications` — `LabRoleUnavailableView`

## Technician (`/dashboard/technician/*` — `requiredRole="TECHNICIAN"`)
- `/dashboard/technician` — `LabRoleDashboardView`
- `/dashboard/technician/worklist` — `LabRoleUnavailableView`
- `/dashboard/technician/sample-receiving` — `LabTechnicianWorkflowView`
- `/dashboard/technician/test-processing` — `LabTechnicianWorkflowView`
- `/dashboard/technician/result-entry` — `LabTechnicianWorkflowView`
- `/dashboard/technician/equipment` — `LabResourcesView`
- `/dashboard/technician/notifications` — `LabRoleUnavailableView`

## Pathologist (`/dashboard/pathologist/*` — `requiredRole="PATHOLOGIST"`)
- `/dashboard/pathologist` — `LabRoleDashboardView`
- `/dashboard/pathologist/pending-reviews` — `LabRoleUnavailableView`
- `/dashboard/pathologist/result-review` — `LabPathologistWorkflowView`
- `/dashboard/pathologist/report-verification` — `LabPathologistWorkflowView`
- `/dashboard/pathologist/digital-signature` — `LabPathologistWorkflowView`
- `/dashboard/pathologist/quality-control` — `LabQcView`
- `/dashboard/pathologist/notifications` — `LabRoleUnavailableView`

## Preserved Legacy Workbench
- `/lab` — Preserved without breaking changes.
