# AAROGEN — Printing Partner Component Guide (`PRINTING_PARTNER_PORTAL_COMPONENT_GUIDE.md`)

- `PrintingModuleHeader.tsx`: Breadcrumbs, title, subtitle, and actions.
- `PrintingDashboardView.tsx`: Hero banner, Print Security Policy notice, live connected organizations count (`GET /laboratories`), honest KPIs, and quick links to all 14 modules.
- `PrintingProfileView.tsx`: GSTIN & 5 MB PDF/PNG/JPEG facility verification form + honest `UnavailableBanner`.
- `PrintingServicesView.tsx`: Service catalog validation form (8 categories, paper size, price > 0, MOQ), search/category filter, and `EmptyState`.
- `PrintingRequestsView.tsx`: Search/status filter + `EmptyState`.
- `PrintingJobsView.tsx`: 8-stage job lifecycle visualization + search/status filter + `EmptyState`.
- `PrintingDocumentsView.tsx`: Strict 4-point Healthcare Document Security summary + honest `UnavailableBanner` + `EmptyState`.
- `PrintingQueueView.tsx`: Queue status filter + `EmptyState`.
- `PrintingQualityControlView.tsx`: 6-point print quality checklist validation + `EmptyState`.
- `PrintingDeliveriesView.tsx`: Dispatch & tracking validation form + `EmptyState`.
- `PrintingInvoicesView.tsx`: Payment status filter + `EmptyState`.
- `PrintingMessagesView.tsx`: Job clarification form with 5 MB PDF/PNG/JPEG attachment validation.
- `PrintingNotificationsView.tsx`: Category filter (`ALL`, `REQUESTS`, `JOBS`, `QC`, `DELIVERIES`, `PAYMENTS`) + `EmptyState`.
- `PrintingAnalyticsView.tsx`: Date range filter + honest `EmptyState`.
- `PrintingSettingsView.tsx`: Live `/auth/password-reset/request` + HttpOnly/CSRF session summary.
