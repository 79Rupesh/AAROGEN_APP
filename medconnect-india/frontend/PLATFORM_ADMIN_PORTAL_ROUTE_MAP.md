# AAROGEN — Platform Admin Route Map (`PLATFORM_ADMIN_PORTAL_ROUTE_MAP.md`)

All `/admin/*` routes are wrapped by `src/app/admin/layout.tsx` (`ProtectedRoute requiredRole="PLATFORM_ADMIN"`). `/platform` remains preserved.

| # | Route | Feature Component |
|---|-------|-------------------|
| 01 | `/admin` & `/admin/dashboard` | `AdminDashboardView` |
| 02 | `/admin/organizations` | `AdminOrganizationsView` |
| 03 | `/admin/users` | `AdminBoundaryView` (Users) |
| 04 | `/admin/doctor-verification` | `AdminBoundaryView` (Doctor Verification) |
| 05 | `/admin/laboratory-verification` | `AdminBoundaryView` (Lab Verification) |
| 06 | `/admin/roles-permissions` | `AdminRolesPermissionsView` |
| 07 | `/admin/subscriptions` | `AdminBoundaryView` (Subscriptions) |
| 08 | `/admin/modules` | `AdminModulesView` |
| 09 | `/admin/analytics` | `AdminBoundaryView` (Analytics) |
| 10 | `/admin/security` | `AdminBoundaryView` (Security Monitoring) |
| 11 | `/admin/audit-logs` | `AdminBoundaryView` (Audit Logs) |
| 12 | `/admin/support` | `AdminBoundaryView` (Support Tickets) |
| 13 | `/admin/notifications` | `AdminBoundaryView` (Notifications) |
| 14 | `/admin/configuration` | `AdminBoundaryView` (System Config) |
| 15 | `/admin/compliance` | `AdminBoundaryView` (Compliance) |
| 16 | `/admin/system-health` | `AdminSystemHealthView` |
| 17 | `/admin/settings` | `AdminSettingsView` |
