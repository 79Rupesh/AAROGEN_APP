# AAROGEN — Doctor Portal Repository Audit (`DOCTOR_PORTAL_AUDIT.md`)

**Audit Date:** 2026-12-02  
**Frontend Directory:** `medconnect-india/frontend`  
**Framework & Versions:** Next.js `15.1.7` (App Router), React `19.0.0`, TypeScript `5.7.3`, Tailwind CSS `3.4.17`.

---

## 1. What Already Exists

1. **Monolithic Doctor Portal Page (`src/app/dashboard/doctor/page.tsx`):**
   - 1,136-line single-file client component using internal tab state (`OVERVIEW`, `PROFILE`, `VERIFICATION`, `REQUESTS`, `PATIENTS`, `REPORTS`, `HISTORY`, `NOTIFICATIONS`, `SETTINGS`) instead of dedicated App Router sub-routes.
   - Integrates with `GET /doctors/me`, `POST /doctors/profile/enroll`, `POST /doctors/encryption-key/challenge`, `POST /doctors/encryption-key`, `POST /doctors/encryption-key/revoke`, `GET /doctors/laboratories`, `POST /doctors/consent-requests`, `GET /doctors/consent-requests`, `GET /doctors/patients`, `GET /doctors/reports`, `GET /doctors/reports/{id}/encrypted`, and `GET /doctors/notifications`.
2. **Doctor Zero-Knowledge Cryptography (`src/lib/crypto.ts`, `src/lib/keystore.ts`):**
   - Doctor X25519 vault (`createDoctorVault`, `unlockDoctorVault`, `lockDoctorVault`, `loadDoctorVaultFromStorage`, `saveDoctorVaultToStorage`, `getActiveDoctorPrivateKey`).
   - Proof-of-Possession MAC (`computeDoctorKeyPopMac`) for X25519 public key enrollment and rotation.
   - Browser-side AES-256-GCM PDF decryption (`decryptReportPdf` with `aad_context`), SHA-256 integrity verification (`computeBlobSha256Hex`), and Ed25519 signature verification (`verifyReportSignature`).
3. **Authentication & Shared UI (`src/lib/auth-context.tsx`, `src/lib/api.ts`, `src/components/ProtectedRoute.tsx`, `src/components/AppShell.tsx`, `src/components/ui/*`):**
   - HttpOnly cookie sessions + `X-CSRF-Token` double-submit header + 401 refresh + 15-min inactivity timeout.

---

## 2. What Is Partially Implemented

1. **Doctor Portal Routing:** Only `/dashboard/doctor` exists; the remaining 14 sub-routes (`/profile`, `/verification`, `/patients`, `/find-patient`, `/patient-requests`, `/consultations`, `/clinical-notes`, `/diagnosis`, `/prescriptions`, `/test-orders`, `/reports`, `/notifications`, `/settings`, `/access-history`) do not exist yet.
2. **Doctor Verification:** `POST /doctors/profile/enroll` records NMC number, specialization, and clinic name with `is_doctor_verified = false`, but document upload/preview/resubmission and rejection reason APIs are not implemented in the backend.
3. **Laboratory Test Orders:** `GET /doctors/laboratories` and `GET /laboratories/{id}/catalog` exist, but `POST /doctors/test-orders` does not exist yet.

---

## 3. What Is Missing

### Missing Frontend Routes (to implement):
- `/dashboard/doctor/layout.tsx`
- `/dashboard/doctor/profile`
- `/dashboard/doctor/verification`
- `/dashboard/doctor/patients`
- `/dashboard/doctor/find-patient`
- `/dashboard/doctor/patient-requests`
- `/dashboard/doctor/consultations`
- `/dashboard/doctor/clinical-notes`
- `/dashboard/doctor/diagnosis`
- `/dashboard/doctor/prescriptions`
- `/dashboard/doctor/test-orders`
- `/dashboard/doctor/reports`
- `/dashboard/doctor/notifications`
- `/dashboard/doctor/settings`
- `/dashboard/doctor/access-history`

### Missing Backend Endpoints (must show honest unavailable states, zero fake data):
- `POST /api/v1/doctors/verification/documents` & `GET /api/v1/doctors/verification/status`
- `GET /api/v1/doctors/patients/search` (pre-consent Health ID lookup; currently `POST /doctors/consent-requests` validates Health ID directly to prevent patient enumeration)
- `GET / POST / PUT /api/v1/doctors/consultations`
- `GET / POST / PUT /api/v1/doctors/clinical-notes`
- `GET / POST / PUT /api/v1/doctors/diagnoses`
- `GET / POST / PUT /api/v1/doctors/prescriptions`
- `GET / POST /api/v1/doctors/test-orders`
- `PATCH /api/v1/doctors/notifications/{id}/read`
- `GET /api/v1/auth/sessions` & `DELETE /api/v1/auth/sessions/{id}`

---

## 4. What Can Be Reused

- `src/lib/api.ts` (`apiFetch`), `src/lib/auth-context.tsx` (`useAuth`), `src/lib/crypto.ts`, `src/lib/keystore.ts`.
- `src/components/ProtectedRoute.tsx`, `src/components/AppShell.tsx`, `src/components/ui/*`.
- `GET /laboratories/{id}/catalog` endpoint already in `src/lib/api/endpoints.ts`.

---

## 5. What Needs Refactoring

- Decompose the 1,136-line `src/app/dashboard/doctor/page.tsx` into `src/features/doctor/` (`types/`, `services/`, `hooks/`, `components/`) and thin Next.js App Router pages under `src/app/dashboard/doctor/*/page.tsx`.
- Update `src/lib/navigation.ts` so Doctor Portal sidebar navigation exposes all Doctor Portal routes cleanly.
- Update `src/lib/api/endpoints.ts` with canonical doctor endpoints.

---

## 6. Security & Compatibility Concerns

1. **Doctor Verification Authority:** Never display `Verified` unless `overview.is_doctor_verified === true` from `GET /doctors/me`.
2. **Consent & Scope Enforcement:** Pending requests must never expose patient records; expired/revoked consents must be blocked; PDF decryption must preserve X25519 PoP + AES-256-GCM (`aad_context`) + SHA-256 + Ed25519 signature checks.
3. **No Patient Enumeration:** `find-patient` must not fabricate patient details or leak unverified patient records.
4. **Scope Isolation:** Do not modify Patient Portal, Lab Portal, or backend files.
