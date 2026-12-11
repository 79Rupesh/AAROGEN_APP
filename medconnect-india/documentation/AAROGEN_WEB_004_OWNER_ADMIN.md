# AAROGEN — WEB-004 Lab Owner / Admin Guide

- **Component:** `frontend-vite/src/pages/lab/LabOwnerDashboardPage.tsx` & `LabGovernancePage.tsx`.
- **Capabilities:** Laboratory overview, small-cell privacy-suppressed patient counts (`<5 (Suppressed)`), active staff management (`GET`/`PATCH /members`), diagnostic catalog & pricing (`GET`/`POST /catalog`), reagents & analyzers (`GET /reagents`, `/resources`), released reports summary, and daily operations/revenue/audit logs (`GET /operations`).
- **Sandbox Boundary:** Multi-branch creation, site-verification activation, and dual-approval ownership transfers (`BRANCH-002`) remain isolated in `backend/app/branch_sandbox/` and are explicitly disclosed.
