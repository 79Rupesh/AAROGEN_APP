# AAROGEN — SECURITY-003 SCA Report

| Ecosystem | Tool / Command | Result | Status |
|---|---|---|---|
| `frontend-vite` | `npm audit --omit=dev` | `found 0 vulnerabilities` (exit `0`) | `VERIFIED` |
| `frontend` (Next.js) | `npm audit --omit=dev` | `found 0 vulnerabilities` (exit `0`) | `VERIFIED` |
| `apps/desktop` | `npm audit --omit=dev` | `found 0 vulnerabilities` (exit `0`) | `VERIFIED` |
| Python (`pip-audit`) | `pip-audit` | Binary `NOT_FOUND` locally; configured in `.github/workflows/security.yml` | `NOT EXECUTED` |
| Rust (`cargo-audit`) | `cargo-audit` | Binary `NOT_FOUND` locally | `NOT EXECUTED` |
| Containers (`trivy`) | `trivy` | Binary `NOT_FOUND` / Docker Engine `BLOCKED` | `NOT EXECUTED` |
