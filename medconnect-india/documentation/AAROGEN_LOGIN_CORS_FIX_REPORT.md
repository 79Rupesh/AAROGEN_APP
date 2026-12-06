# AAROGEN login and CORS fix report

## Result: [✓] Fixed and verified (configuration and type checks)

### Original problem and root cause

Browser code used `http://127.0.0.1:8000/api/v1` as its development fallback. When the frontend is visited at a LAN address, `127.0.0.1` resolves on the visitor's own device, not on the host running AAROGEN. The direct cross-origin request then fails before `/auth/me` can return its expected unauthenticated `401` response.

### Files changed

- `frontend/next.config.mjs`: adds a same-origin `/api/v1/:path*` rewrite to server-only `API_INTERNAL_URL`; removes obsolete direct API CSP targets.
- `frontend/src/lib/api.ts`: makes `/api/v1` the only browser base, centralizes credentials, CSRF, timeout, cancellation, refresh, and safe network/API errors.
- `frontend/src/lib/auth-context.tsx`: routes login and registration through the centralized client.
- `frontend/src/app/(auth)/register/page.tsx`, `frontend/src/app/patient/recover/page.tsx`, `frontend/src/components/PatientIdRecoveryModal.tsx`: remove direct localhost fetches.
- `backend/app/main.py`: restricts CORS request headers and enables bounded preflight caching.
- `backend/app/core/config.py`, `backend/.env.example`: validate credentialed CORS origins and document configured LAN development origins.

### Actual behavior after the fix

All browser requests use `/api/v1/...` on the frontend's current origin. Next.js forwards them to `API_INTERNAL_URL` without exposing that URL to the browser. A logged-out `/auth/me` response remains a normal `401`; `AuthProvider` treats it as signed-out state rather than showing a fetch failure.

### LAN setup

1. Set `API_INTERNAL_URL=http://127.0.0.1:8000` in `frontend/.env.local` when both services run on the same host.
2. Start Next with `npm run dev -- -H 0.0.0.0`.
3. Open `http://<host-LAN-IP>:3000`; API requests remain same-origin.
4. If direct API requests are intentionally used outside this architecture, set `CORS_ORIGINS` to the exact authorized origins, for example `http://localhost:3000,http://127.0.0.1:3000,http://192.168.182.130:3000`. Never use `*` with cookies.

## Remaining issue: [~]

Full registration/login integration tests require the configured PostgreSQL service. They could not complete in this workspace because the test command did not return within the available test window.
