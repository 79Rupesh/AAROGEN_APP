# AAROGEN — Supplier Role Permissions (`SUPPLIER_PORTAL_ROLE_PERMISSIONS.md`)

- **Authentication Guard:** `src/app/dashboard/supplier/layout.tsx` wraps all 14 Supplier Portal routes in `ProtectedRoute`.
- **Vendor Scope:** Suppliers can only manage their own profile, products, inventory, quotations, orders, deliveries, invoices, and commercial messages once Phase 6 backend supplier RBAC (`SUPPLIER` role + tenant/vendor ownership checks) is deployed.
- **Explicit Restrictions:** Suppliers cannot self-verify accounts, cannot modify global product categories, cannot access patient clinical records/reports, and cannot mark invoices paid without payment-provider confirmation.
