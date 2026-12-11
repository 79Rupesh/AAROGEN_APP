# AAROGEN — WEB-004-VERIFY Security Report

- **Tenant & Session Isolation:** HttpOnly cookies + `X-CSRF-Token` + 15-min inactivity guard; zero `localStorage` auth tokens. `401` revoked/expired sessions clear `csrf_token` and redirect to `/login`.
- **Membership & Role Enforcement:** `LabRoleGuard` blocks inactive memberships (`403 No Active Laboratory Membership`) and unauthorized lab roles (`403 Insufficient Laboratory Role`); server-side `TenantSecurityDependency` + PostgreSQL RLS remain authoritative.
- **Branch Admin Invoice Void:** Frontend and backend (`billing.py:610-653`) enforce identical rules: only unpaid invoices (`paid == 0`), mandatory reason (`>= 3` chars), `409` on paid/partially paid invoices, permanent `INVOICE_CANCELLED` audit event.
- **Small-Cell Privacy:** `formatSmallCellCount` suppresses non-zero patient aggregates `< 5` (`<5 (Suppressed)`).
- **PostgreSQL 18.4 RLS & Crypto (`run_parity.py --vault002`):** `98/98` passed, `Public relation/column/ACL snapshot matched before and after VAULT-002.`
