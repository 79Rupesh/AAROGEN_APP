# AAROGEN — Platform Admin Portal Architecture (`PLATFORM_ADMIN_PORTAL_ARCHITECTURE.md`)

## 1. Feature-Based Organization

- **Route Layer (`src/app/admin/**` + `/platform`):** `src/app/admin/layout.tsx` (`ProtectedRoute requiredRole="PLATFORM_ADMIN"`) + 18 App Router pages (`/admin`, `/admin/dashboard`, and 16 specialized sub-routes). `/platform` remains active and compatible.
- **Feature Module (`src/features/platform-admin/`):**
  - `types/platformAdmin.types.ts`: Interfaces for `AdminLaboratory`, `SystemHealthStatus`, `AdminRoleDefinition`, `PlatformModuleItem`.
  - `services/platformAdmin.service.ts`: Centralized `apiFetch` service wrapping `/laboratories`, `/health`, and `/auth/password-reset/request`.
  - `components/`: `AdminModuleHeader` + modular views covering all 17 Platform Admin areas.

## 2. Security & Least-Privilege Principles

- Platform Admin is strictly non-clinical: zero patient medical reports, diagnoses, prescriptions, or decrypted PHI are ever exposed.
- Audit logs are immutable (no edit/delete actions).
- Secrets, environment variables, and database credentials are never exposed.
