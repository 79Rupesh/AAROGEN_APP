# MedConnect India — Universal Application Architecture

**Date:** 2026-11-25  
**Stack:** Next.js 15.1.7 (App Router), React 19, TypeScript 5.7, Tailwind CSS 3.4, FastAPI, PostgreSQL 18 (RLS)  
**Architecture Model:** Single Unified Responsive Web Application + Installable Progressive Web App (PWA)  

---

## 1. Core Architectural Decision

MedConnect India operates as **one unified application** across desktop, tablet, and mobile devices rather than separate native codebases:
- **Shared Backend:** FastAPI REST APIs (`/api/v1/*`) with PostgreSQL 18 Row-Level Security (`SET LOCAL app.current_tenant_id`).
- **Shared Authentication & CSRF:** `HttpOnly`, `SameSite=Lax` `access_token` and `refresh_token` cookies paired with Double-Submit `csrf_token` / `X-CSRF-Token` validation and `cache: "no-store"` on all API calls.
- **Responsive Shell (`AppShell.tsx`):**
  - **Desktop (`>=1024px`):** Persistent role-aware left sidebar + sticky top bar + main content area.
  - **Tablet (`768px–1023px`):** Compact top bar + slide-over navigation drawer.
  - **Mobile (`<768px`):** Compact top header + slide-over drawer + touch-friendly fixed bottom navigation bar (`44px–48px` tap targets).

---

## 2. Installable PWA & Zero-PHI Caching Architecture

- **Manifest:** `frontend/public/manifest.webmanifest` (`name: "MedConnect India"`, `display: "standalone"`, `theme_color: "#0369a1"`, `192x192` & `512x512` maskable PNG icons).
- **Service Worker (`frontend/public/sw.js`):**
  - Caches **only** immutable static build assets (`/_next/static/`, `/icons/`, `/manifest.webmanifest`).
  - **Strictly bypasses** all `/api/` calls, cross-origin requests, authenticated HTML pages, and decrypted PDF `blob:` URLs so no sensitive PHI is ever persisted in Cache Storage.
- **CSP Preservation:** `next.config.mjs` retains `default-src 'self'`, `object-src 'none'`, and adds `worker-src 'self'; manifest-src 'self';`.

---

## 3. Role-Based Navigation & Authorization Boundary

- Frontend navigation (`frontend/src/lib/navigation.ts`) adapts to the authenticated user's verified backend claims (`user.is_platform_admin` and active `user.memberships[].role`).
- **Backend Authoritativeness:** Client-side navigation and `ProtectedRoute` only improve UX; every API endpoint enforces JWT + `UserSession` + RBAC + PostgreSQL RLS server-side.
