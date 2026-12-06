# AAROGEN Authentication 401 Fix Report

## Status Summary
- `[✓] Fixed and verified` — Unnecessary `:3000/api/v1/auth/me` and `:3000/api/v1/auth/refresh` 401 console errors on unauthenticated page loads
- `[✓] Fixed and verified` — Single-flight refresh lock, logout guard, and 401 vs 403 vs 500/network differentiation
- `[✓] Fixed and verified` — Same-origin `/api/v1` proxy alignment and unused `NEXT_PUBLIC_API_URL` cleanup

## Verified Root Causes
1. **Unconditional `/auth/me` on mount for logged-out visitors (`frontend/src/lib/auth-context.tsx`)**:
   - `AuthProvider` mounted globally in `RootLayout` and unconditionally called `fetchUserProfile()` -> `apiFetch("/auth/me")` on every page load, even when no session cookies were present.
   - For unauthenticated visitors, `/api/v1/auth/me` rightly returned HTTP `401 Unauthorized` from FastAPI (`get_current_user`).
2. **Unconditional `/auth/refresh` fallback on every 401 (`frontend/src/lib/api.ts`)**:
   - When `/auth/me` returned `401`, `apiFetch` unconditionally issued `POST /api/v1/auth/refresh` even though no `csrf_token` / `refresh_token` cookie existed and without checking logout state.
   - FastAPI `/api/v1/auth/refresh` returned `401 Unauthorized` (`Refresh token missing`), producing two red `401` console errors on every unauthenticated visit.
3. **Missing single-flight refresh lock & error separation (`frontend/src/lib/api.ts`, `frontend/src/components/ProtectedRoute.tsx`)**:
   - Concurrent `401` responses could trigger simultaneous `POST /api/v1/auth/refresh` calls, risking refresh-token rotation collisions.
   - `fetchUserProfile()` collapsed network/500 errors into `setUser(null)` instead of exposing `authError`.
4. **Env configuration mismatch (`frontend/.env.local`)**:
   - `frontend/.env.local` defined `NEXT_PUBLIC_API_URL="http://127.0.0.1:8000/api/v1"` even though `api.ts` uses same-origin `API_BASE = "/api/v1"` and `next.config.mjs` enforces `connect-src 'self'` with `rewrites()` to `API_INTERNAL_URL`.

## Changes Implemented
- **[frontend/src/lib/api.ts](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/frontend/src/lib/api.ts)**:
  - Added `hasSessionCookie()` and `clearCsrfCookie()` based on the non-HttpOnly `csrf_token` double-submit cookie set by `/auth/login` and `/auth/refresh`.
  - Added a module-level single-flight `refreshAccessToken()` lock (`refreshPromise`) so concurrent `401`s share a single `POST /api/v1/auth/refresh` call.
  - Excluded `/auth/login`, `/auth/register`, `/auth/refresh`, and `/auth/logout` from refresh retry, added `isLoggingOut` guard (`setLoggingOutState`), and separated `401`/`403` from `500`/network failures.
- **[frontend/src/lib/auth-context.tsx](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/frontend/src/lib/auth-context.tsx)**:
  - Skips `/auth/me` on mount when `!hasSessionCookie()` (eliminating unauthenticated `401` console noise while preserving HttpOnly cookie security).
  - Exposed `authError`, `clearAuthError`, and `retrySession` so network/server errors are surfaced rather than treated as normal logouts.
  - Clears `csrf_token` client-side and sets `setLoggingOutState(true)` on `logout()`.
- **[frontend/src/components/ProtectedRoute.tsx](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/frontend/src/components/ProtectedRoute.tsx)**:
  - Displays a recoverable session/connection error UI with "Retry Connection" and "Go to Login" when `authError` is present instead of blindly redirecting.
- **[frontend/.env.local](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/frontend/.env.local)**:
  - Replaced unused `NEXT_PUBLIC_API_URL` with `API_INTERNAL_URL="http://127.0.0.1:8000"`.
- **[backend/app/api/v1/auth.py](file:///c:/Users/hp/OneDrive/Desktop/Abhi/medconnect-india/backend/app/api/v1/auth.py)**:
  - Aligned `delete_cookie` attributes (`secure=is_prod`, `path`) in `/auth/logout` with `set_cookie`.
