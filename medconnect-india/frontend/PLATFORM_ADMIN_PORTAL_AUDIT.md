# AAROGEN — Platform Admin Portal Repository Audit (`PLATFORM_ADMIN_PORTAL_AUDIT.md`)

**Audit Date:** 2026-12-02  
**Frontend Directory:** `medconnect-india/frontend`  
**Framework & Versions:** Next.js `15.1.7` (App Router), React `19.0.0`, TypeScript `5.7.3`, Tailwind CSS `3.4.17`.

---

## 1. Existing Platform Admin State

1. **Existing Route (`src/app/platform/page.tsx`):**
   - 154-line client component protected by `ProtectedRoute requiredRole="PLATFORM_ADMIN"`.
   - Fetches live laboratories via `GET /api/v1/laboratories` and renders `OVERVIEW`, `LABS`, and `UnavailableBanner` for 10 unimplemented tabs (`USERS`, `DOCTORS`, `VERIFICATION`, `SUBSCRIPTIONS`, `TRANSACTIONS`, `ANALYTICS`, `SECURITY`, `AUDIT`, `SUPPORT`, `SETTINGS`).
2. **Backend API Audit (`backend/app/api/v1/`):**
   - Live reusable endpoints for Platform Admin:
     - `GET /api/v1/laboratories` & `POST /api/v1/laboratories` (laboratory tenant listing & onboarding)
     - `GET /api/v1/health` (live API & database connectivity status)
     - `GET /api/v1/auth/me` & `POST /api/v1/auth/password-reset/request`
   - **Missing Backend Endpoints:** Global user directory/suspension, Doctor NMC/HPR verification queue, Laboratory verification documents, Role & Permission assignment matrix, Subscriptions/Billing, Feature Flags, Platform Analytics, Security Monitoring events, Global Audit Logs, Support Tickets, Platform Notifications, System Configuration, and Compliance expiry tracking.
3. **Reusable Components & Services:**
   - `src/lib/api.ts`, `src/lib/auth-context.tsx`, `src/components/ProtectedRoute.tsx`, `src/components/AppShell.tsx`, `src/components/ui/*`.

---

## 2. Implementation Plan

1. Preserve `/platform` (`getDefaultRouteForUser` compatibility) and implement `/admin/*` protected by `src/app/admin/layout.tsx` (`ProtectedRoute requiredRole="PLATFORM_ADMIN"`).
2. Build `src/features/platform-admin/` (`types/`, `services/`, `components/`) covering all 17 Platform Admin modules.
3. Connect live `/laboratories`, `/health`, and `/auth/password-reset/request` APIs; render honest `UnavailableBanner` + `EmptyState` for unimplemented admin APIs with zero fake data and strict zero-PHI clinical isolation.
4. Preserve Patient, Doctor, Laboratory, Supplier, and Printing Partner Portals without modification.
