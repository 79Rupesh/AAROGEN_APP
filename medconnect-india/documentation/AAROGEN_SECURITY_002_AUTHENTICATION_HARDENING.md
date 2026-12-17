# AAROGEN — SECURITY-002 Authentication Hardening

- **Password Hashing:** Argon2id (`backend/app/core/security.py`).
- **Session & Refresh Tokens:** Short-lived JWT access tokens (`900s`) + opaque refresh tokens with server-side `user_sessions` tracking, rotation, reuse revocation, and logout revocation (verified by `run_parity.py --auth004`: `203 passed, 34 skipped` Python, `32 passed` NestJS parity).
- **Privileged MFA:** TOTP MFA (`app/core/mfa.py`, `user_mfa_factors`) enforced on Central Admin routes (`/api/v1/admin/*` via `admin_access.py`) and verified end-to-end in Chromium (`run_admin001_chromium.py`).
- **Browser Session Hygiene:** HttpOnly cookies + `X-CSRF-Token` validation; zero long-lived auth tokens in `localStorage`.
