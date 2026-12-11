# AAROGEN — WEB-001 Migration Plan (Next.js -> React + Vite)

## 1. Coexistence & Zero-Breakage Strategy
- `medconnect-india/frontend/` (Next.js 15) remains **intact and unmodified** during WEB-001.
- `medconnect-india/frontend-vite/` runs independently on port `5173` proxying `/api/v1` to `http://127.0.0.1:8000`, sharing the exact same backend auth cookies and API contracts.

## 2. Phased Cutover Roadmap
1. **Phase 1 (WEB-001 — Completed):** Foundation, design system, cookie/CSRF single-flight auth, Patient/Doctor/Lab role-aware portal shells, PHR UI primitives, and Vitest test suite.
2. **Phase 2 (Parity Expansion):** Port client-side report decryption (`@noble/curves` + `@noble/hashes` keystore), QR card rendering, and detailed order/result/QC forms from `frontend/src/` into `frontend-vite/src/`.
3. **Phase 3 (Backend Route Activation):** Connect `PHR-001`, `VAULT-002`, and `BRANCH-002` production endpoints once backend cutover is approved.
4. **Phase 4 (Cutover):** Run Playwright E2E parity suite against both apps; switch reverse proxy upstream from Next.js to Vite static bundle (`dist/`).
