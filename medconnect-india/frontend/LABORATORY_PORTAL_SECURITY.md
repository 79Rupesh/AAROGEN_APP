# AAROGEN — Laboratory Portal Security & Workflow (`LABORATORY_PORTAL_SECURITY.md`)

1. **Multi-Tenant Isolation:** Every request targets the authenticated user's active membership `laboratory_id` (`activeLab?.laboratory_id`), with backend RLS enforcing tenant boundaries.
2. **Role-Based Route Protection:** Each role prefix (`/dashboard/lab-admin`, `/dashboard/receptionist`, `/dashboard/technician`, `/dashboard/pathologist`) is wrapped in its own `layout.tsx` with `ProtectedRoute requiredRole="..."`.
3. **Session & CSRF Protection:** All API calls go through `apiFetch` (`credentials: "include"`, `X-CSRF-Token`, 401 refresh).
4. **No Fake Clinical Data or Payments:** Missing list/billing/analytics endpoints render `UnavailableBanner` + `EmptyState`. Technicians cannot sign reports; Pathologist signing calls `POST /reports/sign` directly.
