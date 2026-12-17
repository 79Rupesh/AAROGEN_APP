# AAROGEN BACKEND AUTHENTICATION & AUTHORIZATION CONSISTENCY

## 1. Cross-Service Auth Model

- **Session Authority:** `user_sessions` + `users` in PostgreSQL, validated server-side via JWT (`HS256`) or HttpOnly cookies with CSRF protection.
- **Password Security:** Argon2id hashing with transparent `password_needs_rehash()` upgrade on successful login.
- **Privileged MFA:** `user_mfa_factors` (`0025_security_001_mfa`) + 15-minute `require_doctor_session` MFA assurance (`backend/app/api/doctor_access.py`).
- **Workstation Enforcement:** Pathologist signing and report release enforce `BROWSER_WORKSTATION_REQUIRED` — mobile clients remain blocked from pathologist signing.
- **NestJS Read-Only Parity:** `backend-nest/src/auth/session.ts` & `tenant.ts` verify sessions against `aarogen_auth_reader` with zero write privileges.
