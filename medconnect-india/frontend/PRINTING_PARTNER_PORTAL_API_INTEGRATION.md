# AAROGEN — Printing Partner API Integration (`PRINTING_PARTNER_PORTAL_API_INTEGRATION.md`)

## 1. Live Connected Endpoints

| Feature | Method & Path | Consumer |
|---------|---------------|----------|
| Session Identity | `GET /api/v1/auth/me` | `auth-context.tsx` |
| Password Reset | `POST /api/v1/auth/password-reset/request` | `PrintingSettingsView.tsx` |
| Active Organizations Directory | `GET /api/v1/laboratories` | `PrintingDashboardView.tsx` |

## 2. Missing Backend APIs (Phase 6 — Honest Unavailable States Rendered)

- `GET / PUT /api/v1/printing-partners/profile`, `POST /api/v1/printing-partners/documents`
- `GET / POST / PATCH /api/v1/printing-partners/services`
- `GET / POST /api/v1/printing-partners/requests`
- `GET / PATCH /api/v1/printing-partners/jobs`
- `GET /api/v1/printing-partners/job-documents`
- `GET / PATCH /api/v1/printing-partners/queue`
- `GET / POST /api/v1/printing-partners/quality-control`
- `GET / POST / PATCH /api/v1/printing-partners/deliveries`
- `GET / POST /api/v1/printing-partners/invoices`
- `GET / POST /api/v1/printing-partners/messages`
- `GET / PATCH /api/v1/printing-partners/notifications`
- `GET /api/v1/printing-partners/analytics`
- `GET / PUT /api/v1/printing-partners/settings`
