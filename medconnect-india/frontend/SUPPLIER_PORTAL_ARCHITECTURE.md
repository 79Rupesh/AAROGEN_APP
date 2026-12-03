# AAROGEN — Supplier Portal Architecture (`SUPPLIER_PORTAL_ARCHITECTURE.md`)

## 1. Feature-Based Organization

- **Route Layer (`src/app/dashboard/supplier/**`):** `layout.tsx` (`ProtectedRoute`) + 14 thin App Router pages.
- **Feature Module (`src/features/supplier/`):**
  - `types/supplier.types.ts`: Canonical interfaces for Supplier Profile, Product, Category, Inventory, Lab Request, Quotation, Order, Delivery, Invoice, Message, Notification, and Analytics.
  - `services/supplier.service.ts`: Centralized `apiFetch` service wrapping `/laboratories`, `/auth/password-reset/request`, and typed `/suppliers/*` boundaries.
  - `components/`: `SupplierModuleHeader` + 14 modular view components.
- **Shared Core (`src/lib/`, `src/components/ui/`):** Reuses `AppShell`, `ProtectedRoute`, `StatCard`, `StatusBadge`, `UnavailableBanner`, `EmptyState`, `LoadingSkeleton`, `SearchInput`.

## 2. Privacy & Isolation Boundaries

- Suppliers are strictly separated from patient clinical data (zero PHI, zero patient reports, zero diagnoses).
- Suppliers cannot self-verify accounts or fabricate payments/deliveries/orders.
