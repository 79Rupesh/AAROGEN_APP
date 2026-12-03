# Frontend component guide

Use `components/ui` for shared cards, fields, dialogs, tables, badges, loading, error and empty states. Use `AppShell` for responsive top/sidebar/mobile navigation, `ProtectedRoute` for client-side route gating, and `LabPortalShell` for lab-role workflows. `RoleDashboardView` is for concise role landing pages with live, tenant-scoped metrics.

New feature-specific presentation belongs under `features/<domain>/components`; shared UI should only be promoted to `components/ui` after it has more than one real consumer. Interactive forms must show loading, validation and backend errors; unavailable API capability must use an explicit unavailable state rather than sample clinical data.
