# AAROGEN ADMIN-001 ARCHITECTURE

- **FastAPI Sole Writer:** `backend/app/api/v1/admin.py` mounted at `/api/v1/admin`.
- **Least Privilege:** Platform admins do not receive PostgreSQL `SUPERUSER` or `BYPASSRLS`, have no arbitrary SQL or balance-editing endpoints, and cannot decrypt private patient clinical reports.
- **Frontend Isolation:** `frontend-vite/src/pages/admin/AdminPortal.tsx` mounted at `/admin/*` behind `<ProtectedRoute portal="admin">` (`user.is_platform_admin` required).
