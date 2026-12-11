# AAROGEN ANDROID-002 implementation

The native app uses the existing FastAPI patient enrollment, password reset and Health ID recovery contracts. The backend clinical and authorization layers remain authoritative. Database schema stays at Alembic revision `0024_lab002_access_enforcement`.

| API under `/api/v1` | Native workflow |
| --- | --- |
| POST `/patients/otp/request` | Request or resend `REGISTRATION` and `ID_RECOVERY` challenges. A typed receipt supplies `resend_after_seconds`. |
| POST `/patients/register` | Consume the registration OTP, verify patient identity under existing matching rules and create a verified portal account. A successful Health Card response confirms enrollment. |
| POST `/patients/otp/verify` | Preserved wire contract for standalone OTP verification. Android enrollment consumes its code in the registration call. |
| POST `/patients/recover` | Consume an ID recovery code and verify demographics. Shared records can require birth year and a fresh code. The returned Health ID is only an identity reference. |
| POST `/auth/password-reset/request`, `/confirm` | Generic request acknowledgement, then one-time reset code confirmation. A successful reset revokes active sessions. |
| POST `/auth/login`, `/refresh`, `/logout` and GET `/auth/me` | Existing JSON bearer lifecycle and live profile. The profile now exposes the existing `is_phone_verified` flag. |
| POST `/auth/register` | Existing generic portal registration retained for web and compatibility. The Android create-account screen uses the verified patient route. |

OTP failures return an allowlisted `X-Aarogen-Error-Code` and, when applicable, `Retry-After`. The app uses localized copy and keeps provider details out of the UI. The backend serializes OTP issuance per purpose and normalized phone and persists rate and resend state before provider dispatch. A missing, rejected or timed-out provider response does not yield a delivery confirmation. Recovery dispatch happens after the public acknowledgement. Unknown recovery candidates follow the same public path with a verifier that can never match a six-digit code. SMTP reset acknowledgement is uniform and precedes provider dispatch.

New audit events are `PATIENT_ACCOUNT_VERIFIED` and `PASSWORD_RESET_COMPLETED`. Codes, passwords and bearer credentials stay out of audit details. Validation errors on the credential, OTP and recovery routes expose field locations and error types, with no reflected request values. Existing bearer sessions and browser cookie/CSRF routes retain the same security boundary.

Flutter holds passwords and codes in form memory, clears them when forms close or the app backgrounds, and uses Android-backed secure storage for refresh tokens. Login is single-submission. Refresh is serialized and existing device state is removed when the server rejects the session. A timed-out provider or offline logout produces a conditional user message. Workspace choices use active server memberships and the explicit doctor flag. Branch Admin requires a branch grant the current profile contract does not supply.

| Changed area | Files |
| --- | --- |
| FastAPI | `backend/app/main.py`, `backend/app/api/v1/auth.py`, `patients.py`, `backend/app/schemas/auth.py`, `patient.py`, `backend/app/services/otp_service.py` |
| NestJS read parity | `backend-nest/src/auth/session.ts`, `profile.ts`, `backend-nest/prisma/auth-reader-grants.sql`. The new projection reads the existing boolean column through the existing read-only role. |
| Flutter | `apps/android/lib/app/app.dart`, `strings.dart`, `lib/core/api_client.dart`, `lib/features/auth/auth_contracts.dart`, `auth_service.dart`, `auth_screen.dart`, `session_controller.dart`, `lib/features/patient/patient_dashboard.dart`, `pubspec.yaml` |
| Test infrastructure | `backend/tests/test_android002.py`, `backend/tests/serve_browser_fixture.py`, `backend-nest/test/run_parity.py`, Android account tests in `test/` and `integration_test/` |

The disposable runner uses mock SMS and a test email mailbox. Android test codes enter an app-private file over ADB from that fixture. Temporary codes never enter an API response or the product APK. [Audit](AAROGEN_ANDROID_002_AUDIT.md)

