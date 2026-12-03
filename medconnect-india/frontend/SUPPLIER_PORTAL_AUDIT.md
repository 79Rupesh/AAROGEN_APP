# AAROGEN — Supplier Portal Repository Audit (`SUPPLIER_PORTAL_AUDIT.md`)

**Audit Date:** 2026-12-02  
**Frontend Directory:** `medconnect-india/frontend`  
**Framework & Versions:** Next.js `15.1.7` (App Router), React `19.0.0`, TypeScript `5.7.3`, Tailwind CSS `3.4.17`.

---

## 1. Existing Supplier Portal State

1. **Existing Route (`src/app/dashboard/supplier/page.tsx`):**
   - 57-line placeholder wrapped in `ProtectedRoute` with 8 internal tab buttons (`OVERVIEW`, `PRODUCTS`, `ORDERS`, `REQUESTS`, `DELIVERIES`, `INVOICES`, `PROFILE`, `SETTINGS`) rendering a single generic `UnavailableBanner` (`Phase 6 Module`).
2. **Backend API Audit (`backend/app/api/v1/router.py`):**
   - Currently mounted routers: `health`, `auth`, `laboratories`, `resources`, `patients`, `diagnostics`, `inventory`, `consent`, `doctors`, `qc`.
   - **No `/api/v1/suppliers/*` backend router exists yet.**
   - **No `SUPPLIER` role exists yet in `LaboratoryRole` or `User` model** (though `GET /api/v1/laboratories` and `POST /api/v1/auth/password-reset/request` and `GET /api/v1/auth/me` are live and reusable).
3. **Reusable Components & Services:**
   - `src/lib/api.ts` (`apiFetch`, CSRF handling), `src/lib/auth-context.tsx` (`useAuth`), `src/components/ProtectedRoute.tsx`, `src/components/AppShell.tsx`, `src/components/ui/*` (`StatCard`, `StatusBadge`, `LoadingSkeleton`, `EmptyState`, `ErrorState`, `UnavailableBanner`, `DataTable`, `SearchInput`).

---

## 2. Gap Analysis

- **Missing Frontend Routes:** `/dashboard/supplier/profile`, `/products`, `/categories`, `/inventory`, `/requests`, `/quotations`, `/orders`, `/deliveries`, `/invoices`, `/messages`, `/notifications`, `/analytics`, `/settings`, plus `/dashboard/supplier/layout.tsx`.
- **Missing Backend APIs (must show honest `UnavailableBanner` / `EmptyState`, zero fake data):**
  - `/api/v1/suppliers/profile`, `/api/v1/suppliers/documents`
  - `/api/v1/suppliers/products`, `/api/v1/suppliers/categories`
  - `/api/v1/suppliers/inventory`
  - `/api/v1/suppliers/requests`, `/api/v1/suppliers/quotations`
  - `/api/v1/suppliers/orders`, `/api/v1/suppliers/deliveries`, `/api/v1/suppliers/invoices`
  - `/api/v1/suppliers/messages`, `/api/v1/suppliers/notifications`, `/api/v1/suppliers/analytics`, `/api/v1/suppliers/settings`

---

## 3. Implementation Plan

1. Refactor `/dashboard/supplier` into `src/features/supplier/` (`types/`, `services/`, `components/`) + `src/app/dashboard/supplier/layout.tsx` + all 14 sub-routes.
2. Connect live `/auth/me`, `/auth/password-reset/request`, and `/laboratories` where applicable.
3. Build validated UI forms and typed service boundaries for all 14 modules with honest `UnavailableBanner` + `EmptyState` for unimplemented `/suppliers/*` endpoints.
4. Preserve all Patient, Doctor, and Laboratory Portals without modification.
