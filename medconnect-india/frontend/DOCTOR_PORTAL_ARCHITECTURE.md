# AAROGEN — Doctor Portal Architecture (`DOCTOR_PORTAL_ARCHITECTURE.md`)

## 1. Architectural Pattern

The AAROGEN Doctor Portal follows a **feature-based modular Next.js App Router architecture** inside `medconnect-india/frontend`:

- **Route Layer (`src/app/dashboard/doctor/**`):** Thin App Router pages protected by `src/app/dashboard/doctor/layout.tsx` (`ProtectedRoute`).
- **Feature Module Layer (`src/features/doctor/`):**
  - `types/doctor.types.ts`: Canonical TypeScript interfaces for `DoctorOverview`, `DoctorConsentRequestItem`, `DoctorAuthorizedPatientItem`, `DoctorSharedReportItem`, `DoctorNotificationItem`, `DoctorVerifiedEnvelope`, and `LabCatalogTestItem`.
  - `services/doctor.service.ts`: Centralized `apiFetch` service layer using `src/lib/api/endpoints.ts`.
  - `hooks/useDoctorPortalData.ts`: Shared data hydration hook for overview, laboratories, consent requests, authorized patients, shared reports, and notifications.
  - `components/`: 14 modular views + `DoctorPortalHeader.tsx` + `DoctorVaultPanel.tsx`.
- **Shared Security & UI Layer (`src/lib/`, `src/components/`):**
  - `auth-context.tsx` & `api.ts` (HttpOnly cookies + CSRF + 401 refresh + 15-min inactivity timeout).
  - `crypto.ts` & `keystore.ts` (X25519 Proof-of-Possession enrollment/rotation/revocation, AES-256-GCM PDF decryption with `aad_context`, SHA-256 + Ed25519 verification).
  - `src/components/ui/*` (`StatCard`, `StatusBadge`, `LoadingSkeleton`, `EmptyState`, `ErrorState`, `UnavailableBanner`, `UserAvatar`).
