# MedConnect India — Reusable Frontend Components

## UI Primitives (`src/components/ui/`)
- `StatCard`: Metric card with icon, label, value, and subtext.
- `StatusBadge`: Accessible pill with indicator dot and label (`success`, `warning`, `error`, `info`, `neutral`).
- `DataTable`, `SearchInput`, `FilterBar`, `Pagination`: Sortable, searchable, paginated responsive table.
- `LoadingSkeleton`, `EmptyState`, `ErrorState`, `UnavailableBanner`: Consistent async and Phase 6 states.
- `ResponsiveModal`, `ConfirmationDialog`, `ToastAlert`: Accessible dialogs (`role="dialog"`, `role="alert"`).
- `FormField`, `PasswordField`: Labeled inputs with password visibility toggle.
- `PageHeader`, `Breadcrumbs`, `UserAvatar`, `ActivityTimeline`, `NotificationPanel`.

## Domain & Shell Components
- `AppShell` (`src/components/AppShell.tsx`): Unified public navbar / portal sidebar + mobile bottom navigation + PWA install prompt.
- `PublicFooter` (`src/components/PublicFooter.tsx`): Shared public website footer.
- `LabPortalShell` (`src/components/LabPortalShell.tsx`): Shared tenant-aware shell for Lab Admin, Pathologist, Technician, and Receptionist portals.
- `DigitalPatientCard`, `ManageDoctorAccess`, `PatientIdRecoveryModal`, `ProtectedRoute`, `PwaRegistrar`.
