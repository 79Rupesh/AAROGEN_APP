# Frontend design and security guide

## Design system

The portal uses a calm healthcare palette: navy for structure, teal for primary actions, white surfaces for clinical data, and semantic green/amber/red only for status. The shared `AppShell` provides role-aware navigation, responsive mobile navigation, keyboard focus states, and consistent spacing. Reusable UI components live in `frontend/src/components/ui/`.

## UI rules for new work

- Use the shared shell and UI primitives before creating a new page-level pattern.
- Make buttons, controls and labels keyboard-accessible; retain visible `:focus-visible` treatment.
- Use responsive tables or stacked cards for narrow screens.
- Every API-driven view needs loading, empty, error, and retry states.
- Never show seeded examples, simulated telemetry, or optimistic success copy as live clinical information.
- Use status labels that state the truth: `Not connected`, `Configuration required`, or `Unavailable` when integration state is unknown.

## Browser-side security boundaries

- Authentication uses HttpOnly cookies; access tokens must not be stored in `localStorage` or session storage.
- Mutating API calls use the CSRF token forwarding in `src/lib/api.ts`.
- The browser must never receive database passwords, signing keys, OTP peppers, storage credentials, or service-provider secrets. Only `NEXT_PUBLIC_*` configuration is browser-visible.
- Frontend role menus are convenience only. FastAPI permission checks and PostgreSQL RLS remain the authorization boundary.
- Do not render raw external HTML or use `dangerouslySetInnerHTML` for clinical input.
- Do not log patient records, access tokens, OTPs, QR payloads, encryption key material, or raw analyzer messages to the browser console.

## Before release

1. Run `npm run build`.
2. Run backend tests from `backend`: `python -m pytest -q`.
3. Confirm production HTTPS, secure cookie configuration, allowed CORS origins, and CSP/security headers at Nginx.
4. Test each sensitive operation with an unauthorized user and a user from a different tenant.
5. Perform a dependency audit and remediate within the documented compatibility process.
