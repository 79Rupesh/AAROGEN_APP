# AAROGEN — Patient Portal Component Guide (`PATIENT_PORTAL_COMPONENT_GUIDE.md`)

## 1. Patient Feature Components (`src/features/patient/components/`)

- `PatientPortalHeader.tsx`: Standardized breadcrumb (`Patient Portal > Current Page`), page title, subtitle, and optional action slot.
- `PatientVaultPanel.tsx`: Self-contained X25519 cryptographic vault manager (Create with >=8-char passphrase & register public key via `PUT /patients/me/public-key`, Unlock into memory, Lock & purge memory, Export encrypted JSON backup, Import encrypted JSON backup).
- `PatientDashboardView.tsx`: Module 01 overview with welcome banner, Health ID card, 4 real-data KPI cards, Quick Actions, Recent Reports, Pending Access Requests, Recent Activities, and Notifications Preview.
- `PatientProfileView.tsx`: Module 02 read-only verified identity identifiers + validated demographic form with honest `UnavailableBanner` for unimplemented backend profile-update/photo endpoints.
- `PatientHealthIdView.tsx`: Module 03 permanent Health ID display, clipboard copy, issued metadata, and recovery link when absent.
- `PatientDigitalCardView.tsx`: Module 04 wrapper around `DigitalPatientCard` + QR privacy guarantee notice.
- `PatientReportsView.tsx`: Module 05 searchable/filterable report list, metadata details modal, `PatientVaultPanel`, browser-side AES-256-GCM decryption, SHA-256 + Ed25519 signature verification, and embedded PDF viewer/download.
- `PatientTestHistoryView.tsx`: Module 06 searchable/filterable laboratory test history derived from published reports + honest `UnavailableBanner` for pre-publication sample tracking.
- `PatientMedicalHistoryView.tsx`: Module 07 5-section clinical history layout (`Previous Diagnoses`, `Allergies`, `Medical Conditions`, `Prescriptions`, `Previous Consultations`) with honest `UnavailableBanner` & `EmptyState`.
- `PatientDoctorsView.tsx`: Module 08 doctor relationships derived from `/consent/me` with status filtering and verification badges.
- `PatientShareRecordsView.tsx`: Module 09 guided 4-step least-privilege sharing workflow (`POST /consent`) + shortcut to pending doctor requests (`/patient/consent`).
- `PatientConsentView.tsx`: Module 10 wrapper around `ManageDoctorAccess`.
- `PatientNotificationsView.tsx`: Module 11 real consent audit & report event feed with category filter and session-local read tracking.
- `PatientSecurityView.tsx`: Module 12 account verification status, password reset trigger (`/auth/password-reset/request`), `PatientVaultPanel`, current session summary, honest `UnavailableBanner` for multi-device sessions & login history, and audit timeline.

## 2. Reused Shared Components (`src/components/`)

- `AppShell.tsx`: AAROGEN top header, desktop dark navy sidebar (`#123D50`), mobile drawer, and mobile bottom navigation.
- `DigitalPatientCard.tsx`: AAROGEN Digital Health Card with `qrcode` rendering, print, and PNG download.
- `ManageDoctorAccess.tsx`: Consent approval/rejection/revocation with confirmation dialogs and X25519 key re-wrapping.
- `ProtectedRoute.tsx`: Redirects unauthenticated visitors to `/login`.
- `src/components/ui/*`: `StatCard`, `StatusBadge`, `LoadingSkeleton`, `EmptyState`, `ErrorState`, `UnavailableBanner`, `ActivityTimeline`, `UserAvatar`.
