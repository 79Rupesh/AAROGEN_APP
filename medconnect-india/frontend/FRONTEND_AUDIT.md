# Frontend audit

Audit date: 30 November 2026.

## Current architecture

The application is a Next.js App Router application using React, TypeScript, Tailwind CSS, Lucide, Playwright and a PWA service worker. `src/app` owns routes, `src/components` owns shared presentation, and `src/lib` owns authentication, API transport, navigation and browser-only cryptographic helpers.

The existing UI already has a polished public site, patient vault/report portal, doctor consent portal, laboratory workbench, role dashboards, platform console, PWA registration, responsive shell and reusable UI primitives.

## Routes

Public routes are `/`, `/about`, `/services`, `/contact`, `/faq`, `/privacy`, and `/terms`. Authentication routes are `/login` and `/register`; patient recovery is `/patient/recover`. Protected product routes are `/patient`, `/lab`, `/dashboard/doctor`, `/dashboard/lab-admin`, `/dashboard/receptionist`, `/dashboard/technician`, `/dashboard/pathologist`, `/dashboard/supplier`, `/dashboard/printing-partner`, and `/platform`.

There are no hospital portal routes or hospital-specific workflows.

## Authentication, authorization and API integration

`AuthProvider` hydrates `/auth/me` from HttpOnly cookies. `apiFetch` uses `credentials: include`, adds the double-submit CSRF header to mutations, disables response caching and attempts one cookie refresh after a 401. `ProtectedRoute` prevents anonymous and role-inappropriate views. Backend authorization and database RLS remain authoritative.

`src/lib/api/endpoints.ts` is the endpoint registry. Feature services, such as `features/laboratory/services/laboratory.service.ts`, own API calls rather than page components duplicating paths. Existing sensitive browser cryptography remains in `lib/crypto.ts` and encrypted key-vault storage remains in `lib/keystore.ts`.

## Preserved security-sensitive features

- Cookie session and CSRF behavior; no token is put in localStorage.
- X25519 patient/doctor vaults, in-browser report decryption, capsule sharing and Ed25519 verification.
- Consent-based doctor sharing and patient Health ID recovery/card flows.
- PWA assets; decrypted reports are not added to the service-worker cache.
- Tenant-scoped laboratory API calls and platform-admin PHI restriction messaging.

## Findings and migration plan

The largest components are the patient dashboard, doctor portal and laboratory workbench. They are working feature shells, so this iteration avoids a risky mechanical split. Shared dashboard metric fetching was moved to a laboratory service and endpoint constants are centralized. Subsequent changes should extract one tab/workflow at a time into `features/<domain>` with its service, types and components.

The current backend has no APIs for supplier, printing-partner, billing, appointments, broad platform administration or several laboratory operation modules. The UI deliberately displays unavailable states instead of fabricated records.

## Compatibility risks

The frontend relies on a backend at `NEXT_PUBLIC_API_URL` (or local `http://127.0.0.1:8000/api/v1`) that permits cookie credentials and CSRF cookies. A multi-laboratory account can select an active laboratory at login only where the existing backend accepts `active_laboratory_id`; a membership-switch endpoint is not currently exposed.
