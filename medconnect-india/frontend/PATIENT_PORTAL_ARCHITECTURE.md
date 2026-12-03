# AAROGEN — Patient Portal Architecture (`PATIENT_PORTAL_ARCHITECTURE.md`)

## 1. Architectural Pattern

The AAROGEN Patient Portal uses a **feature-based modular Next.js App Router architecture** inside `medconnect-india/frontend`:

- **Thin Route Layer (`src/app/patient/**`):** Each route file composes a single feature view component, protected by `src/app/patient/layout.tsx` (`ProtectedRoute` for all authenticated patient routes, with `/patient/recover` kept accessible for self-service recovery).
- **Feature Module Layer (`src/features/patient/`):**
  - `types/patient.types.ts`: Canonical TypeScript interfaces matching backend schemas.
  - `services/patient.service.ts`: Centralized `apiFetch` wrappers using `src/lib/api/endpoints.ts`.
  - `hooks/usePatientPortalData.ts`: Shared data hydration hook (`card`, `reports`, `consents`, `history`, loading/error states, refresh).
  - `components/`: 12 modular view components + `PatientPortalHeader.tsx` + `PatientVaultPanel.tsx`.
- **Shared Core & Security Layer (`src/lib/`, `src/components/`):**
  - `src/lib/auth-context.tsx` & `src/lib/api.ts`: HttpOnly cookie session + CSRF double-submit + 401 refresh + 15-min inactivity timeout.
  - `src/lib/crypto.ts` & `src/lib/keystore.ts`: X25519 keypair, PBKDF2-SHA256 + AES-256-GCM vault, AES-256-GCM PDF decryption, SHA-256 + Ed25519 verification, and patient-to-doctor key re-wrapping.
  - `src/components/DigitalPatientCard.tsx` & `src/components/ManageDoctorAccess.tsx`: Reused across `/patient/digital-card` and `/patient/consent`.
  - `src/components/ui/*`: Shared `StatCard`, `StatusBadge`, `LoadingSkeleton`, `EmptyState`, `ErrorState`, `UnavailableBanner`, `ActivityTimeline`, `UserAvatar`.

## 2. Module Relationships

- **Dashboard (`/patient`)** aggregates real-time data from `usePatientPortalData()` and links directly to all sub-modules.
- **Health ID (`/patient/health-id`)** and **Digital Health Card (`/patient/digital-card`)** share `GET /patients/card` without duplicating or regenerating IDs.
- **Medical Reports (`/patient/reports`)** and **Security (`/patient/security`)** share `PatientVaultPanel` for X25519 private-key vault management.
- **My Doctors (`/patient/doctors`)**, **Share Records (`/patient/share-records`)**, and **Consent Management (`/patient/consent`)** all operate on real backend consent grants (`GET /consent/me`, `POST /consent`, `POST /consent/{id}/approve|reject|revoke|capsules`).
