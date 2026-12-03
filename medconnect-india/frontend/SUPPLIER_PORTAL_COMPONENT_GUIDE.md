# AAROGEN — Supplier Portal Component Guide (`SUPPLIER_PORTAL_COMPONENT_GUIDE.md`)

- `SupplierModuleHeader.tsx`: Breadcrumbs, title, subtitle, and actions.
- `SupplierDashboardView.tsx`: Hero banner, live connected laboratories count (`GET /laboratories`), honest KPIs, and quick links to all 14 modules.
- `SupplierProfileView.tsx`: GSTIN regex & document file-type/size validation + honest `UnavailableBanner`.
- `SupplierProductsView.tsx`: SKU/category/price/MOQ validation form, search/category filter, and `EmptyState`.
- `SupplierCategoriesView.tsx`: Read-only display of 9 standard AAROGEN laboratory product categories.
- `SupplierInventoryView.tsx`: Batch/expiry & non-negative stock validation form + `EmptyState`.
- `SupplierRequestsView.tsx`: Live lab count, zero-PHI privacy notice, search/status filter, and `EmptyState`.
- `SupplierQuotationsView.tsx`: Subtotal/GST/delivery total calculator & validation form + `EmptyState`.
- `SupplierOrdersView.tsx`: 6-stage fulfillment lifecycle visualization + search/status filter + `EmptyState`.
- `SupplierDeliveriesView.tsx`: Dispatch & tracking validation form + `EmptyState`.
- `SupplierInvoicesView.tsx`: Payment status filter + `EmptyState`.
- `SupplierMessagesView.tsx`: Commercial messaging form with PDF/PNG/JPEG attachment validation (max 5 MB).
- `SupplierNotificationsView.tsx`: Category filter (`ALL`, `REQUESTS`, `QUOTATIONS`, `ORDERS`, `PAYMENTS`, `INVENTORY`) + `EmptyState`.
- `SupplierAnalyticsView.tsx`: Date range filter + honest `EmptyState` (zero fabricated charts).
- `SupplierSettingsView.tsx`: Live `/auth/password-reset/request` + HttpOnly/CSRF session summary.
