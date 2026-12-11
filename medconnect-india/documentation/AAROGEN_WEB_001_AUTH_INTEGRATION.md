# AAROGEN — WEB-001 Auth Integration

## 1. Cookie & CSRF Session Model
- **No `localStorage` tokens:** Access and refresh tokens remain exclusively in `HttpOnly` cookies managed by the backend.
- **Same-origin proxy:** All requests target `/api/v1/*`, proxied by Vite (`vite.config.ts`) in development and by the reverse proxy in production.
- **CSRF Protection:** Mutating methods (`POST`, `PUT`, `PATCH`, `DELETE`) read the `csrf_token` cookie and send `X-CSRF-Token`.
- **Single-flight Refresh:** Concurrent `401` responses share a single `refreshPromise` calling `POST /api/v1/auth/refresh`, preventing token-rotation race conditions. Requests to `/auth/{login,register,refresh,logout}` bypass refresh retry.
- **Inactivity Timeout:** Authenticated sessions automatically invoke `logout()` after 15 minutes of user inactivity.

## 2. Route & Role Enforcement
- `ProtectedRoute` distinguishes `401` (unauthenticated redirect to `/login`) from `403` (renders `Insufficient Laboratory Role` without weakening auth).
- Staff/Doctor accounts without a `global_patient_id` are routed away from `/patient` to their operational portal.
- Laboratory sub-routes enforce `allowedLabRoles` matching the user's active `LaboratoryMembership.role`.
