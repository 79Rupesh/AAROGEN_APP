# AAROGEN — Printing Partner Role Permissions (`PRINTING_PARTNER_PORTAL_ROLE_PERMISSIONS.md`)

- **Authentication Guard:** `src/app/dashboard/printing-partner/layout.tsx` wraps all 14 routes in `ProtectedRoute`.
- **Partner Scope:** Partners can access only their own profile, services, requests addressed to them, assigned jobs, and job-linked documents once Phase 6 backend RBAC (`PRINTING_PARTNER` role) is deployed.
- **Explicit Restrictions:** No self-verification, no global category modification, no unrestricted patient record search, no public report URLs, and no payment marking without confirmation.
