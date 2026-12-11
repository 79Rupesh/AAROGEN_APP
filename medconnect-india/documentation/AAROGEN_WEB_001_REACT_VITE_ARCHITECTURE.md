# AAROGEN — WEB-001 React + Vite Architecture

## 1. Directory Structure (`medconnect-india/frontend-vite/`)
- `index.html`: Document shell with semantic title and viewport configuration.
- `vite.config.ts`: React plugin, `@/` path alias, `/api/v1` dev proxy to `http://127.0.0.1:8000`, and Vitest (`jsdom`) configuration.
- `src/styles/tokens.css` & `src/index.css`: Approved AAROGEN color tokens, Tailwind directives, and accessible focus/skip-link styles.
- `src/lib/api/`:
  - `types.ts`: Canonical TypeScript interfaces (`User`, `LaboratoryMembership`, `PatientCard`, `MedicalTimelineItem`, `ConsentRecord`, `DoctorOverview`, `LabOrderSummary`, etc.).
  - `endpoints.ts`: Single source of truth for `/api/v1/*` paths, separating mounted production routes from unmounted sandbox routes (`phrSandboxPlanned`).
  - `client.ts`: `apiFetch` with `credentials: "include"`, `X-CSRF-Token`, single-flight `/auth/refresh`, and `ApiError` status classification.
- `src/lib/auth/`:
  - `AuthContext.tsx`: Session hydration, login, register, logout, role helper, and 15-minute inactivity timeout.
  - `navigation.ts`: Role-based default route resolution (`getDefaultRouteForUser`) and role-filtered portal navigation (`PATIENT_NAV_GROUPS`, `DOCTOR_NAV_GROUPS`, `getLabNavGroups`).
- `src/components/ui/`: `BrandLogo`, `Button`, `Card`, `StatusBadge`, `States` (`LoadingState`, `EmptyState`, `ErrorState`), `DataTable`, `ErrorBoundary`.
- `src/components/layout/`: `PortalShell` (responsive sidebar + mobile drawer + skip link) and `ProtectedRoute`.
- `src/components/phr/`: `VerificationStatusBadge`, `MedicalTimeline`, `LabReportCard`, `PrescriptionCard`, `DocumentList`, `ConsentControls`.
- `src/pages/`: `HomePage`, `LoginPage`, `RegisterPage`, `patient/PatientPortal`, `doctor/DoctorPortal`, `lab/LabPortal`.
