# AAROGEN — WEB-004 Security Report

- **Authentication & Sessions:** HttpOnly cookies + `X-CSRF-Token` + 15-min inactivity guard; zero `localStorage` auth tokens; `401` revoked/expired session clears CSRF cookie and surfaces re-auth.
- **Role & Tenant Isolation:** `LabRoleGuard` restricts routes by `LaboratoryMembership.role`; inactive memberships (`is_active: false`) are blocked (`403`). Server-side `TenantSecurityDependency` + PostgreSQL RLS remain authoritative.
- **Small-Cell Privacy:** `formatSmallCellCount` suppresses `0 < count < 5` patient counts (`<5 (Suppressed)`).
- **Cryptographic Key Custody:** Pathologist Ed25519 signing keys are generated in-browser (`generateEd25519KeyPair`), held in volatile memory only, and never transmitted to the backend (`signing-keys/enroll` receives `public_key_hex` + PoP signature only).
- **Production Isolation:** Zero production schema changes, zero production migrations, `branch_sandbox` and `phr` remain unmounted in `router.py`, Patient Portal & Doctor Portal & Next.js `frontend/` remain intact.
