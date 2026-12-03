# AAROGEN — Platform Admin Security (`PLATFORM_ADMIN_PORTAL_SECURITY.md`)

1. **Zero-PHI Administrative Isolation:** No patient medical records, clinical notes, or decryption keys are accessible in `/admin/*`.
2. **No Secret Exposure:** Database credentials, environment variables, passwords, and tokens are never rendered or logged.
3. **Immutable Audit Trail:** `/admin/audit-logs` provides zero edit/delete actions.
4. **Session Security:** Uses HttpOnly cookies, `X-CSRF-Token` headers, and 15-minute inactivity auto-logout.
