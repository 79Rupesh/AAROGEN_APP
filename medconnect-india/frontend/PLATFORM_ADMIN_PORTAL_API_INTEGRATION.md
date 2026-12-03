# AAROGEN — Platform Admin API Integration (`PLATFORM_ADMIN_PORTAL_API_INTEGRATION.md`)

## 1. Live Connected Endpoints

| Feature | Method & Path | Consumer |
|---------|---------------|----------|
| Session Identity | `GET /api/v1/auth/me` | `auth-context.tsx` |
| Password Reset | `POST /api/v1/auth/password-reset/request` | `AdminSettingsView.tsx` |
| Organizations List & Onboarding | `GET / POST /api/v1/laboratories` | `AdminDashboardView.tsx`, `AdminOrganizationsView.tsx` |
| System Health Probe | `GET /api/v1/health` | `AdminDashboardView.tsx`, `AdminSystemHealthView.tsx` |

## 2. Missing Backend APIs (Honest Unavailable States Rendered)

- `PATCH /api/v1/admin/organizations/{id}/status` & non-lab organization onboarding
- `GET / PATCH /api/v1/admin/users`
- `GET / POST /api/v1/admin/doctor-verification`
- `GET / POST /api/v1/admin/laboratory-verification`
- `GET / POST / PATCH /api/v1/admin/roles-permissions`
- `GET / POST /api/v1/admin/subscriptions`
- `GET / PATCH /api/v1/admin/modules`
- `GET /api/v1/admin/analytics`
- `GET / POST /api/v1/admin/security-events`
- `GET /api/v1/admin/audit-logs`
- `GET / POST / PATCH /api/v1/admin/support-tickets`
- `GET / PATCH /api/v1/admin/notifications`
- `GET / PUT /api/v1/admin/configuration`
- `GET /api/v1/admin/compliance`
