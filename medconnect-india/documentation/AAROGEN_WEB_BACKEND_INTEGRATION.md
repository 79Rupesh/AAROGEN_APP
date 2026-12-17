# AAROGEN WEB BACKEND INTEGRATION

- **Next.js (`frontend/`):** Configured behind Nginx `/` in `docker-compose.yml` and `docker-compose.staging.yml` with `API_INTERNAL_URL=http://backend:8000` and same-origin `/api/v1` calls.
- **Vite SPA (`frontend-vite/`):** Patient (`WEB-002`), Doctor (`WEB-003`), and Laboratory (`WEB-004`) portals consume `/api/v1` via `frontend-vite/src/lib/api/client.ts` with HttpOnly cookies + CSRF header and browser X25519/AES-GCM/Ed25519 verification.
- **Staging Selection:** `docker-compose.staging.yml` preserves Next.js as the containerized `/` upstream while `frontend-vite` remains verified via Vitest + Vite build.
