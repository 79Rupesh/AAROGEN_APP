# AAROGEN — Printing Partner Document Workflow (`PRINTING_PARTNER_PORTAL_DOCUMENT_WORKFLOW.md`)

1. **Authorization:** A document is accessible only when linked to an `Accepted` / `Printing Queued` / `Printing in Progress` print job addressed to the authenticated Printing Partner.
2. **Transfer & Audit:** Every preview/download must be server-verified and recorded in audit logs with actor, job ID, and timestamp.
3. **Expiration & Retention:** Access automatically terminates upon job completion, revocation, or expiration.
