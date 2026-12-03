# AAROGEN — Platform Admin Role Permissions (`PLATFORM_ADMIN_PORTAL_ROLE_PERMISSIONS.md`)

- **Layout Guard:** `src/app/admin/layout.tsx` enforces `ProtectedRoute requiredRole="PLATFORM_ADMIN"`.
- **Sub-Role Least-Privilege Matrix:** `Super Admin`, `Organization Admin`, `Verification Admin`, `Support Admin`, `Security Admin` (displayed in `AdminRolesPermissionsView.tsx`).
- **Clinical Boundary:** Platform Admin is strictly non-clinical and never receives unrestricted access to patient medical history, diagnoses, prescriptions, or decrypted reports.
