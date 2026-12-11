# AAROGEN — WEB-004 Pathologist Guide

- **Component:** `frontend-vite/src/pages/lab/PathologistDashboardPage.tsx`.
- **Capabilities:** Clinical verification worklist (`TECH_REVIEWED` & `PATHOLOGIST_VERIFIED`), critical/delta alerts acknowledgement (`POST /critical-alerts/{id}/acknowledge`), parameter verification (`POST /results/verify`), personal Ed25519 signing key enrollment (`POST /signing-keys/enroll` with PoP, private key held in volatile browser memory only), and X25519 + AES-GCM + Ed25519 report signing & release (`POST /reports/sign`).
- **Security:** Enforces all order parameters `PATHOLOGIST_VERIFIED` and active personal signing key before certification.
