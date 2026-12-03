# AAROGEN — Printing Partner-Laboratory Integration (`PRINTING_PARTNER_PORTAL_LAB_INTEGRATION.md`)

1. **Live Integration:** `printingPartnerService.getConnectedOrganizations()` queries `GET /api/v1/laboratories`.
2. **Target Print Fulfillment Flow (Awaiting Phase 6 Backend APIs):**
   `Lab Print Request -> Partner Review/Quote -> Lab Approval -> Job Created -> Scoped Document Available -> Print & QC -> Dispatch & Delivery Confirmation -> Invoice & Payment`.
3. **Preserved Laboratory Portal:** Existing Laboratory Portal workflows remain unchanged.
