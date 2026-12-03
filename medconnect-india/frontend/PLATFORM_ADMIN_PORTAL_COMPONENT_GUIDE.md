# AAROGEN — Platform Admin Component Guide (`PLATFORM_ADMIN_PORTAL_COMPONENT_GUIDE.md`)

- `AdminModuleHeader.tsx`: Breadcrumbs, title, subtitle, and actions.
- `AdminDashboardView.tsx`: Hero banner, Zero-PHI notice, live organization & health KPIs (`GET /laboratories`, `GET /health`), quick links to all 16 sub-modules, and registered laboratory table.
- `AdminOrganizationsView.tsx`: Live `GET/POST /laboratories` onboarding form + search + `UnavailableBanner` for suspension/supplier/printing orgs.
- `AdminRolesPermissionsView.tsx`: 5-role least-privilege RBAC matrix (`Super Admin`, `Organization Admin`, `Verification Admin`, `Support Admin`, `Security Admin`).
- `AdminModulesView.tsx`: Platform portal & module availability directory.
- `AdminSystemHealthView.tsx`: Live `GET /api/v1/health` probe displaying `status`, `database_connected`, `version`, `environment`, and `timestamp`.
- `AdminSettingsView.tsx`: Live `POST /auth/password-reset/request` + HttpOnly/CSRF session status.
- `AdminBoundaryView.tsx`: Shared search/filter/policy-notice/unavailable-boundary view for pending admin backend modules.
