# AAROGEN ANDROID-002 baseline audit

10 December 2026. The worktree contains existing platform and ANDROID-001 changes. Its published verification records describe 13 Flutter tests, three Android smoke tests and an emulator-installed debug APK. ANDROID-002 starts from the existing FastAPI service, Vite and Next.js clients, Flutter shell, PostgreSQL models and Alembic head `0024_lab002_access_enforcement`.

| Area | Source and baseline finding |
| --- | --- |
| Patient phone verification | `backend/app/api/v1/patients.py`, `backend/app/schemas/patient.py` and `backend/app/services/otp_service.py` implement SMS challenge and consume it during `POST /api/v1/patients/register`. This route creates verified portal credentials when both email and password are supplied. Generic `POST /api/v1/auth/register` creates a portal account without phone verification. |
| Verified state | `backend/app/models/user.py` has `is_phone_verified` and doctor verification fields. `GET /api/v1/auth/me` already returns doctor flags and active memberships. Android requires explicit wire evidence for the existing phone flag. |
| Delivery | `otp_service.py` supports mock and Twilio, peppered verification hashes, expiry, resend cooldown and attempt limits. A Twilio message SID is provider acceptance. `backend/app/services/reset_mail.py` forwards email through SMTP over TLS. The account-recovery response is an acknowledgement before background SMTP delivery. |
| Recovery | `POST /api/v1/auth/password-reset/request` and `/confirm` use opaque, hashed, expiring reset tokens and revoke sessions on password change. `POST /api/v1/patients/recover` consumes an ID_RECOVERY OTP and applies demographic checks. Health IDs convey identity reference only. |
| Sessions and authorization | `backend/app/services/auth_service.py`, `backend/app/api/deps.py` and `backend/app/models/auth.py` validate live bearer sessions, rotate refresh tokens, revoke a replayed family and filter memberships. The browser cookie and CSRF contract is separate and remains in use. |
| Main lab roles and branch scope | `backend/app/models/laboratory.py` and `backend/app/api/deps.py` hold the main roles and permission map. Branch approval and delegation use separate sandbox contracts. A lab role and a branch mandate are distinct. The current profile carries no explicit Branch Admin grant. |
| Flutter foundation | `apps/android/lib/features/auth/` has the bearer and secure-storage paths and basic password and Health ID recovery. Its registration uses generic account creation. The new flow will reuse the authorized SMS enrollment contract. |
| Regression points | `backend-nest/test/run_parity.py`, `backend/tests/test_phase5_patient_identity.py`, `backend/tests/test_endpoint_coverage_audit.py`, existing AUTH-004, branch, VAULT-002 and LAB-002 suites, both web clients and the Android emulator. |

Plan verified in source before changes. Reuse existing patient enrollment and recovery routes, expose verification through the authenticated profile, retain server authorization and test all provider paths in disposable environments. Production SMS and email credentials are outside the isolated test run. [ANDROID-001 audit](AAROGEN_ANDROID_001_AUDIT.md)

