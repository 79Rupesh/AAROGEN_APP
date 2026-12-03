# AAROGEN — Patient Portal Repository Audit (`PATIENT_PORTAL_AUDIT.md`)

**Audit Date:** 2026-12-02  
**Frontend Directory:** `medconnect-india/frontend`  
**Framework & Versions:** Next.js `15.1.7` (App Router), React `19.0.0`, TypeScript `5.7.3`, Tailwind CSS `3.4.17`, `lucide-react` `0.475.0`, `qrcode` `1.5.4`, `@noble/curves` `2.4.0`, `@noble/hashes` `2.4.0`, `@playwright/test` `1.65.1`.

---

## 1. What Already Exists

1. **Authentication & Session Security (`src/lib/auth-context.tsx`, `src/lib/api.ts`, `src/components/ProtectedRoute.tsx`):**
   - Cookie-based HttpOnly JWT session (`credentials: "include"`) with `X-CSRF-Token` double-submit header on mutating requests and automatic single `/auth/refresh` retry on HTTP `401`.
   - 15-minute inactivity auto-logout timer.
   - `ProtectedRoute` guard redirecting unauthenticated users to `/login`.
2. **Zero-Knowledge Cryptography & Keystore (`src/lib/crypto.ts`, `src/lib/keystore.ts`):**
   - Patient X25519 keypair generation & PBKDF2-encrypted browser vault (`localStorage` stores ONLY the encrypted vault envelope, never raw private keys).
   - AES-256-GCM PDF report decryption (`decryptReportPdf`), SHA-256 integrity verification (`computeBlobSha256Hex`), and Ed25519 signature verification (`verifyReportSignature`).
   - Patient-to-doctor X25519 key re-wrapping (`wrapDekForRecipient`, `buildDoctorCapsuleAad`).
   - *Important:* Cryptographic HKDF domain-separation strings (`medconnect-report-key-wrap-v1`, `medconnect-doctor-report-capsule-v1`) and vault storage keys must remain unchanged to preserve backend & existing vault compatibility.
3. **Patient Routes & Components:**
   - `/patient` (`src/app/patient/page.tsx`): A monolithic 1,164-line client component implementing tab-based switching (`OVERVIEW`, `HEALTH_ID`, `CARD`, `REPORTS`, `HISTORY`, `DOCTOR_ACCESS`, `CONSENT`, `FAMILY`, `NOTIFICATIONS`, `HELP`, `SETTINGS`) instead of dedicated App Router sub-routes.
   - `/patient/recover` (`src/app/patient/recover/page.tsx`): Complete OTP + legal-name challenge Health ID recovery flow calling `/patients/otp/request` and `/patients/recover`.
   - `src/components/DigitalPatientCard.tsx`: QR-enabled Digital Health Card using `qrcode` with non-sensitive payload (`pid`, `type`, `issuer`) + print & QR download.
   - `src/components/ManageDoctorAccess.tsx`: Complete Pending/Active/History consent list, Approve/Reject/Revoke confirmation dialogs, and patient-side X25519 key re-wrapping (`POST /consent/{id}/capsules`).
   - `src/components/PatientIdRecoveryModal.tsx`: Modal recovery flow.
4. **Shared UI & Layout (`src/components/AppShell.tsx`, `src/components/ui/*`, `src/lib/navigation.ts`, `src/lib/icons.tsx`):**
   - Reusable `StatCard`, `StatusBadge`, `LoadingSkeleton`, `EmptyState`, `ErrorState`, `UnavailableBanner`, `DataTable`, `ConfirmDialog`, `ActivityTimeline`, `NotificationPanel`, `UserAvatar`.
   - PWA manifest (`public/manifest.webmanifest`) and zero-PHI service worker (`public/sw.js`).

---

## 2. What Is Partially Implemented

1. **Patient Portal Routing:** Only `/patient` and `/patient/recover` exist as routes; the other 11 modules were either tabs inside `src/app/patient/page.tsx` or unavailable stubs.
2. **Branding:** Currently displays `MedConnect India` across `AppShell.tsx`, `layout.tsx`, `manifest.webmanifest`, `Navbar.tsx`, `PublicFooter.tsx`, and `DigitalPatientCard.tsx`. Needs consistent **AAROGEN** branding as requested.
3. **Test History & Notifications:** Currently derived from `/patients/me/reports` and `/consent/me/history` inside `src/app/patient/page.tsx` without dedicated routes or filtering.

---

## 3. What Is Missing (Frontend Modules & Backend Endpoints)

### Missing Frontend Routes (to be implemented):
- `/patient/profile`
- `/patient/health-id`
- `/patient/digital-card`
- `/patient/reports`
- `/patient/test-history`
- `/patient/medical-history`
- `/patient/doctors`
- `/patient/share-records`
- `/patient/consent`
- `/patient/notifications`
- `/patient/security`
- Plus `/patient/layout.tsx` for Patient Portal sub-navigation, breadcrumbs, and consistent shell.

### Missing Backend Endpoints (must show honest unavailable states, no fake data):
- `PUT /patients/me/profile` and `POST /patients/me/photo` (profile editing & avatar upload).
- `GET /patients/me/test-orders` (in-progress lab order tracking before report publication).
- `GET /patients/me/medical-history` (diagnoses, allergies, medical conditions, prescriptions, consultations).
- `GET /doctors/directory` (verified doctor search for patient-initiated sharing; currently `POST /consent` requires a `requesting_tenant_id` laboratory UUID, while doctor-initiated requests arrive via `POST /doctors/consent-requests`).
- `GET /patients/me/notifications` & `PATCH /patients/me/notifications/{id}/read` (persistent read/unread state).
- `GET /auth/sessions`, `DELETE /auth/sessions/{id}`, `GET /auth/login-history` (multi-device session management & login audit log).

---

## 4. What Can Be Reused

- `src/lib/api.ts` (`apiFetch`, `getCsrfToken`) and `src/lib/auth-context.tsx` (`useAuth`).
- `src/lib/crypto.ts` and `src/lib/keystore.ts` (unchanged cryptographic primitives & vault).
- `src/components/DigitalPatientCard.tsx` (updated with AAROGEN branding).
- `src/components/ManageDoctorAccess.tsx` (reused in `/patient/consent`).
- `src/components/ProtectedRoute.tsx` and `src/components/ui/*`.

---

## 5. What Needs Refactoring

- Split the 1,164-line `src/app/patient/page.tsx` into modular `src/features/patient/` services, types, hooks, and components, with thin App Router pages under `src/app/patient/*/page.tsx`.
- Update `src/lib/navigation.ts` and `src/components/AppShell.tsx` so Patient Portal sidebar navigation exposes all 13 modules + Logout cleanly on desktop and mobile.
- Update visible branding from `MedConnect India` to **AAROGEN** across shared layout/metadata/manifest/patient components without breaking crypto domain strings or other portals' core logic.

---

## 6. Compatibility & Security Concerns

1. **Cryptographic Compatibility:** Do NOT alter `HKDF` info strings (`medconnect-...`) in `src/lib/crypto.ts` or `localStorage` vault keys in `src/lib/keystore.ts`.
2. **Backend Immutability:** Backend code and migrations must remain untouched; missing backend capabilities must render honest `UnavailableBanner` / `EmptyState` UI.
3. **QR & Report Security:** QR payload must only carry non-sensitive patient identifier metadata (`pid`, `type`, `issuer`); PDF decryption must always verify SHA-256 + Ed25519 signatures.
