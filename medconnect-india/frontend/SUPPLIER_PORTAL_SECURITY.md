# AAROGEN — Supplier Portal Security (`SUPPLIER_PORTAL_SECURITY.md`)

1. **Zero-PHI Separation:** Supplier workflows are strictly isolated from patient medical reports, diagnoses, and Health IDs.
2. **Document & Attachment Validation:** Business registration documents and message attachments validate MIME type (`PDF`, `PNG`, `JPEG`) and max size (`5 MB`) client-side, with backend validation required before storage.
3. **No Fake Commercial State:** No synthetic orders, quotations, deliveries, or payment confirmations are generated.
4. **Session Protection:** Uses AAROGEN HttpOnly cookies, `X-CSRF-Token` headers, and 15-minute inactivity auto-logout.
