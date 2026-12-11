# AAROGEN ANDROID-001 API integration

Direct requests use the configured FastAPI origin and the `/api/v1` prefix. Routes and payload names come from the workspace implementation.

| Verb and path under `/api/v1` | Implemented mobile use | Source |
| --- | --- | --- |
| POST `/auth/register` | Patient portal account, `full_name`, `email`, `password`, `account_type=PATIENT` | `backend/app/api/v1/auth.py`, `app/schemas/auth.py` |
| POST `/auth/login` | Native credentials to access/refresh tokens | `auth.py` |
| GET `/auth/me` | Live profile, flags and memberships | `auth.py` |
| POST `/auth/refresh` | Explicit refresh token in JSON, rotated response | `auth.py` |
| POST `/auth/logout` | Bearer session revocation | `auth.py` |
| POST `/auth/password-reset/request` and `/auth/password-reset/confirm` | Reset email and supplied token, then new password | `auth.py` |
| POST `/patients/otp/request` | `phone_number` and `purpose=ID_RECOVERY` | `backend/app/api/v1/patients.py` |
| POST `/patients/recover` | `otp_code`, phone and optional legal name and birth year proof | `patients.py` |
| GET `/patients/card` | Card and 14-character numeric Health ID; FastAPI owns eligible issuance | `patients.py` |
| GET `/patients/me/reports` | Authorized report metadata | `patients.py` |
| GET `/patients/me/medical-history` | Protected history summary | `backend/app/api/v1/clinical_entries.py` |
| GET `/patients/me/test-orders` | Count of returned sample-tracking entries | `patients.py` |
| GET `/consent/me` | Count of existing consent metadata records | `backend/app/api/v1/consent.py` |

Password reset delivery and OTP recovery require their existing configured providers. An additional recovery challenge requires a fresh OTP. Card eligibility, issue and linkage stay in FastAPI. Patient appointment reservation and history, consent changes, downloadable reports, QR rendering, checkout, QC, and sign-off are subsequent milestones. The current client makes no calls to booking or branch sandbox routes. Privacy and terms actions open the existing `/privacy` and `/terms` website pages if an approved HTTPS legal origin is configured. There is no legal-acceptance persistence contract in this account-creation endpoint.

`AAROGEN_ENV` accepts `local`, `sandbox`, `staging`, `production`. `AAROGEN_API_BASE_URL` and optional `AAROGEN_LEGAL_ORIGIN` take origins. Explicit staging and production use HTTPS. Debug local defaults to the emulator's host mapping, `http://10.0.2.2:8000`. For physical-device development use approved HTTPS sandbox, or local USB ADB reverse with `http://127.0.0.1:8000` on an authorized debug device. Do not expose a development service publicly.

