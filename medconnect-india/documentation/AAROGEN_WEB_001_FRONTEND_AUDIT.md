# AAROGEN — WEB-001 Frontend Audit

## 1. Existing Next.js Frontend (`medconnect-india/frontend`)
- **Framework & Tooling:** Next.js `^15.1.7`, React `^19.0.0`, TypeScript `^5.7.3`, Tailwind CSS `^3.4.17`, `lucide-react`, `@noble/curves`, `@noble/hashes`, `qrcode`, `@playwright/test`.
- **Route Surface:** 121 routes across `(auth)`, `about`, `admin`, `contact`, `dashboard` (`doctor`, `lab-admin`, `pathologist`, `printing-partner`, `receptionist`, `supplier`, `technician`), `faq`, `lab`, `patient`, `platform`, `privacy`, `services`, `terms`.
- **API Proxy & Security:** `next.config.mjs` proxies `/api/v1/:path*` to `API_INTERNAL_URL || "http://127.0.0.1:8000"` with CSP `connect-src 'self'`.
- **Authentication:** `src/lib/api.ts` and `src/lib/auth-context.tsx` implement `HttpOnly` cookie sessions (`credentials: "include"`), `X-CSRF-Token` from `csrf_token` cookie on state-changing requests, single-flight `refreshAccessToken()` lock (`refreshPromise`), `isLoggingOut` guard, and 15-minute inactivity auto-logout.
- **Branding & Tokens:** `src/app/globals.css` defines `--aarogen-blue: #0756B8`, `--aarogen-cyan: #12B8DC`, `--aarogen-green: #45B936`, `--aarogen-deep-navy: #102B4E`, `--background: #F5F9FC`, `--surface: #FFFFFF`, `--surface-muted: #EEF5F9`, `--foreground: #172B36`, `--muted-foreground: #647782`, `--border-subtle: #D9E4E9`, plus `public/branding/aarogen-logo.png`.

## 2. Gaps & Migration Drivers for Vite (`medconnect-india/frontend-vite`)
- Next.js remains preserved in `medconnect-india/frontend/` until parity is verified.
- Target architecture specifies **React.js + TypeScript + Vite** for the web frontend (and future Tauri desktop shell reuse).
- `frontend-vite` establishes clean, role-isolated portal shells (`/patient/*`, `/doctor/*`, `/lab/*`), typed API contracts, longitudinal PHR UI primitives (`VerificationStatusBadge`, `MedicalTimeline`, `ConsentControls`), and Vitest + React Testing Library automated verification.
