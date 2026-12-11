# AAROGEN ANDROID-003-FIX repository audit

## Starting point

ANDROID-003 already integrates FastAPI session management, the patient workspace, LAB-002 booking, digital health cards, the patient consent UI, and signed PDF viewing. Its LAB-002 emulator case verified booking mutations, browser backup import, and signed report rendering. The milestone left several Android acceptance gaps and shipped a debug APK tied to fixed ADB loopback ports.

Paths beginning with `lib/` or `android/` in this audit are relative to `apps/android/`. The remaining paths are relative to the repository root.

| Area | Existing implementation and affected files | Gap, backend contract, and acceptance |
| --- | --- | --- |
| Sessions and navigation | `apps/android/lib/app/app.dart`, `lib/features/auth/auth_service.dart`, `session_controller.dart`, `lib/core/api_client.dart`, `lib/features/patient/patient_dashboard.dart` | FastAPI login, refresh, profile, registration, OTP, and logout are implemented. Native requests are bound to the session scope. Rerun registration, expiry, refresh, and logout against the disposable main API. |
| PHR | `lib/features/patient/documents_screen.dart`, `android/app/src/main/kotlin/com/aarogen/health/MainActivity.kt`, `backend/app/phr/documents.py` | Isolated PHR uses bearer authorization and authenticated patient UUIDs. The routes list documents, upload an allowlisted Base64 document with an `Idempotency-Key`, and issue and consume a scoped download grant. Android picker-to-PDF acceptance, repeat handling, response validation, and ownership denials require device evidence. |
| Main consent | `lib/features/patient/patient_consent.dart`, `patient_repository.dart`, `backend/app/api/v1/consent.py`, `backend/app/api/v1/doctors.py` | Main FastAPI exposes own grants and event history and accepts owner-only approval, rejection, and revocation. Verify distinct pending grants, unchanged scope, returned status, and denied doctor access after revocation. Exercise a separate patient and an expired session. |
| Key enrollment | `lib/features/patient/patient_vault.dart`, `report_crypto.dart`, `backend/app/api/v1/patients.py`, `backend/app/schemas/patient.py` | The Android flow generates an X25519 key and stores a protected draft before `PUT /api/v1/patients/me/public-key`. `create_only` prevents replacement with a different key. A lost response after the server commits requires explicit handling. Verify restart recovery, public-only submission, and competing public keys. |
| Backup | `lib/features/patient/patient_vault.dart`, `report_crypto.dart`, `frontend-vite/src/lib/crypto/keystore.ts` | Existing encrypted JSON uses X25519, PBKDF2-HMAC-SHA256, and AES-GCM. ANDROID-003 verified browser-to-Android import. Confirm Android export, browser import, wrong passphrase, corruption, version rejection, and key ownership across restarts. |
| Health ID QR | `lib/features/patient/patient_repository.dart`, `patient_dashboard.dart`, `lib/app/app.dart`, `backend/app/api/v1/patients.py`, `backend/app/services/patient_id_service.py`, `frontend-vite/src/lib/qr/healthCardQr.ts` | The app renders the card. There is no native scanning surface. The established `POST /api/v1/patients/qr/resolve` accepts a `pid` and checks active staff membership or platform-admin authority, ID checksum, and the patient registry. A scan must require an authorized lab workspace and return only the identity projection. Test actual web images, invalid payloads and permission denial. The static format has no one-time, expiry, or signature fields. |
| Environment | `lib/app/configuration.dart`, `lib/main.dart`, Android debug and main network security XML | Build definitions exist. Missing development URLs silently fall back to `10.0.2.2:8000`. Require an explicit origin, document emulator/ADB/physical device transport, keep non-loopback and staging/production traffic HTTPS, and maintain sandbox origin restrictions. |
| APK and regression | `apps/android/pubspec.yaml`, Android Gradle, `integration_test/`, `backend-nest/test/run_parity.py`, `apps/android/build/verified/` | Original debug APK is 194,789,162 bytes and contains three ABIs. Analyze archive and Flutter output, run existing regressions, and create new signed debug artifacts and checksums with the previous APKs preserved. |

Production clinical data, delivery providers, and signing are outside the sandbox acceptance setup.

## Verified route contracts

| Request | Accepted input and response | Authority |
| --- | --- | --- |
| `GET /api/v1/auth/me` | Bearer session. Returns account scope, `global_patient_id`, memberships, and registered `patient_public_key`. | Main FastAPI session and active account. |
| `GET /phr/patients/{patient_id}/documents` | Optional `offset`. Returns paginated metadata including `document_id`, `title`, `content_type`, `verification_status`, and `scan_status`. | PHR authenticated owner and row isolation. |
| `POST /phr/patients/{patient_id}/documents/upload` | UUID `Idempotency-Key` and JSON document title, MIME, and Base64 bytes. Returns the document ID, scan and verification status, and SHA-256 receipt. | PHR validates identity, quota, file type and structure, scan outcomes, and private object custody. |
| `POST /phr/patients/{patient_id}/documents/{document_id}/download-authorization` | Bearer session. Returns a short-lived document `token` after source and authorization checks. | Current PHR identity and consent policy. |
| `GET /phr/patients/{patient_id}/documents/{document_id}/download` | Bearer session plus `X-Document-Token`. Returns private PDF, JPEG, or PNG bytes. | Grant bound to actor, session and document, scanner state, and server-side integrity recheck. |
| `GET /api/v1/consent/me` and `GET /api/v1/consent/me/history` | Own grants or audit event list. | Main FastAPI authenticated patient. |
| `POST /api/v1/consent/{id}/approve` | Optional `clinical_access` flag. Returns updated consent. | Ownership, pending status, expiry, and doctor and scope eligibility. |
| `POST /api/v1/consent/{id}/reject` and `POST /api/v1/consent/{id}/revoke` | Reject returns the updated consent. Revoke returns confirmation, followed by a fresh grant read in the app. | Existing decision or revocation authority; revoke also invalidates bound doctor report capsules. |
| `PUT /api/v1/patients/me/public-key` | X25519 `public_key` and `create_only`. Repeating the same key is safe. | Verified patient identity and backend row lock. A different previously registered key yields HTTP 409. |
| `POST /api/v1/patients/qr/resolve` | Opaque `pid`. Returns validated identity and card status with consent still required. | Active lab membership or authorized platform role and registry checksum. |

The PHR route paths belong to the independent PHR application. The remaining routes above belong to main FastAPI. No schema change is required for closure.
