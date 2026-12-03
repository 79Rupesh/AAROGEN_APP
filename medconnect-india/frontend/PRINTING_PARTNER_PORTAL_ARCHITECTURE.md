# AAROGEN — Printing Partner Portal Architecture (`PRINTING_PARTNER_PORTAL_ARCHITECTURE.md`)

## 1. Feature-Based Organization

- **Route Layer (`src/app/dashboard/printing-partner/**`):** `layout.tsx` (`ProtectedRoute`) + 14 thin App Router pages.
- **Feature Module (`src/features/printing-partner/`):**
  - `types/printing-partner.types.ts`: Canonical interfaces for Printing Services, Print Requests, Print Jobs, Scoped Documents, QC Checks, Deliveries, Invoices, and Connected Organizations.
  - `services/printingPartner.service.ts`: Centralized `apiFetch` service wrapping `/laboratories`, `/auth/password-reset/request`, and typed `/printing-partners/*` boundaries.
  - `components/`: `PrintingModuleHeader` + 14 modular view components.
- **Shared Core (`src/lib/`, `src/components/ui/`):** Reuses `AppShell`, `ProtectedRoute`, `StatCard`, `StatusBadge`, `UnavailableBanner`, `EmptyState`, `LoadingSkeleton`, `SearchInput`.
