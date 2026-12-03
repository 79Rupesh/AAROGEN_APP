# AAROGEN — Supplier-Laboratory Integration (`SUPPLIER_PORTAL_LAB_INTEGRATION.md`)

1. **Current Live Integration:** `supplierService.getConnectedLaboratories()` queries `GET /api/v1/laboratories` to display active AAROGEN diagnostic laboratories.
2. **Target B2B Procurement Flow (Awaiting Phase 6 Backend Endpoints):**
   `Lab Requirement -> Lab Purchase Request (/suppliers/requests) -> Supplier Quotation (/suppliers/quotations) -> Lab Acceptance -> Confirmed Order (/suppliers/orders) -> Dispatch & Delivery (/suppliers/deliveries) -> Invoice & Payment (/suppliers/invoices)`.
3. **Preserved Laboratory Portal:** Existing Laboratory Portal inventory (`/reagents`), equipment (`/resources`), and role workflows remain untouched.
