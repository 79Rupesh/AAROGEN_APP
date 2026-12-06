# AAROGEN multi-platform architecture assessment

## Status: [~] Compatibility assessed; native wrappers not yet introduced

### Existing baseline

- Web: Next.js 15, React 19, App Router, Tailwind, PWA manifest/service worker.
- API: FastAPI `/api/v1`, PostgreSQL, cookie sessions with CSRF double-submit protection, role/RLS controls, encrypted-report workflow.
- Branding: approved AAROGEN PNG is at `frontend/public/branding/aarogen-logo.png`.

### Decision

Keep one FastAPI backend and one database. Web, Windows, and Android are clients of the same HTTPS API; no backend secrets, database credentials, or patient records are bundled in native applications.

### Windows: Tauri assessment

Tauri is viable, but must be introduced as a separate wrapper only after web authentication is stable. The static Next export and route/API strategy must be verified first because current server-side Next rewrites require a reachable production API origin. Use Tauri's allowlisted HTTP capability only for the configured HTTPS API, scoped file dialogs for uploads/downloads, and production CSP. Do not enable shell/process access or arbitrary external navigation.

### Android: Capacitor assessment

Capacitor is viable after defining a production API origin. Cookie-based sessions need explicit Android WebView validation: Secure cookies require HTTPS, and the same-origin proxy used by web cannot depend on a local Next server. The preferred native contract is an HTTPS API hostname with exact CORS origin(s), CSRF support, and no token storage in localStorage. Camera/QR and file permissions are deferred until their existing UI flows are connected.

### Required prerequisites

1. HTTPS deployment with an API hostname and certificate validation.
2. A production public-origin/CSRF policy for Tauri and Capacitor WebViews.
3. Native icon derivatives (Windows `.ico`, Android adaptive foreground/background, splash assets) from the approved source artwork.
4. Wrapper-specific connectivity/error handling and device test coverage.

### Security guardrails

- Never embed `API_INTERNAL_URL`, DB credentials, signing keys, or backend secrets.
- Preserve HttpOnly session cookies, CSRF checks, authorization, consent, and RLS.
- No PHI in notifications, logs, deep links, or unencrypted local storage.
- Do not disable TLS or certificate validation.
