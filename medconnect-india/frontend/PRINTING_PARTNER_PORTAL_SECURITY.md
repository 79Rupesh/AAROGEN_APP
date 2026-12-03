# AAROGEN — Printing Partner Security (`PRINTING_PARTNER_PORTAL_SECURITY.md`)

1. **Print Security Policy:** No public report URLs, no unrestricted patient search, and no access outside active, assigned print jobs.
2. **Encryption & Integrity Preserved:** Zero weakening of AES-256-GCM, X25519, or Ed25519 signing; no Base64 replacement.
3. **File & Document Validation:** Business documents and attachments validate `PDF`/`PNG`/`JPEG` MIME types and max `5 MB` size.
4. **Session Protection:** Uses AAROGEN HttpOnly cookies, `X-CSRF-Token` headers, and 15-minute inactivity auto-logout.
