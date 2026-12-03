# AAROGEN — Laboratory Role Permissions (`LABORATORY_PORTAL_ROLE_PERMISSIONS.md`)

| Role | Layout Guard | Permitted Modules | Explicitly Restricted |
|------|--------------|-------------------|-----------------------|
| `LAB_ADMIN` | `ProtectedRoute requiredRole="LAB_ADMIN"` | Overview, Patients, Test Catalog (edit), Orders, Staff, Equipment, Inventory, QC | Cannot approve/sign clinical results as Pathologist |
| `RECEPTIONIST` | `ProtectedRoute requiredRole="RECEPTIONIST"` | Overview, Patient Search, Patient Registration, Test Selection (read-only), Order Creation, Sample Collection | Cannot edit catalog, enter results, or verify/sign reports |
| `TECHNICIAN` | `ProtectedRoute requiredRole="TECHNICIAN"` | Overview, Sample Receiving, Result Entry, Equipment, QC | Cannot approve or digitally sign final reports |
| `PATHOLOGIST` | `ProtectedRoute requiredRole="PATHOLOGIST"` | Overview, Result Review, Report Verification, Ed25519 Digital Signature, QC | Cannot alter billing or non-clinical admin settings |
