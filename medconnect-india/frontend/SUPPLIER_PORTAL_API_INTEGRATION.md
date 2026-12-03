# AAROGEN — Supplier Portal API Integration (`SUPPLIER_PORTAL_API_INTEGRATION.md`)

## 1. Live Connected Endpoints

| Feature | Method & Path | Consumer |
|---------|---------------|----------|
| Session Identity | `GET /api/v1/auth/me` | `auth-context.tsx` |
| Password Reset | `POST /api/v1/auth/password-reset/request` | `SupplierSettingsView.tsx` |
| Active Laboratories Directory | `GET /api/v1/laboratories` | `SupplierDashboardView.tsx`, `SupplierRequestsView.tsx` |

## 2. Missing Backend APIs (Phase 6 — Honest Unavailable States Rendered)

- `GET / PUT /api/v1/suppliers/profile`, `POST /api/v1/suppliers/documents`
- `GET / POST / PATCH /api/v1/suppliers/products`
- `GET /api/v1/suppliers/categories`
- `GET / POST /api/v1/suppliers/inventory`
- `GET / POST /api/v1/suppliers/requests`
- `GET / POST /api/v1/suppliers/quotations`
- `GET / PATCH /api/v1/suppliers/orders`
- `GET / POST / PATCH /api/v1/suppliers/deliveries`
- `GET / POST /api/v1/suppliers/invoices`
- `GET / POST /api/v1/suppliers/messages`
- `GET / PATCH /api/v1/suppliers/notifications`
- `GET /api/v1/suppliers/analytics`
- `GET / PUT /api/v1/suppliers/settings`
