# AAROGEN ANDROID-003 API matrix

All patient requests use the established FastAPI bearer session. Server roles, claims, branch eligibility, owner identity and consent control access. The Flutter client ignores raw error bodies and maps transport failures, 401, 403, 404, 409, validation, throttling and unavailability separately. Browser cookie and CSRF flows remain in both existing web clients. Routes below start at their actual service origin.

| Service and method | Exact route | Input and output | Authoritative source |
| --- | --- | --- | --- |
| Main POST | `/api/v1/auth/login`, `/api/v1/auth/refresh`, `/api/v1/auth/logout` | Login JSON, refresh JSON or bearer logout. Session tokens rotate. | `backend/app/api/v1/auth.py`, ANDROID-001/002 |
| Main GET | `/api/v1/auth/me` | Authenticated profile, user UUID, patient UUID, current public key and membership claims. | `backend/app/api/v1/auth.py`, ANDROID-001/002 |
| Main GET | `/api/v1/patients/card` | Self record with ID, status, issue time and QR object. | `backend/app/api/v1/patients.py` |
| Main GET/PUT | `/api/v1/patients/me/profile` | `PatientProfile` DOB, gender, address and emergency contact. | `backend/app/schemas/patient.py` and patient routes |
| Main PUT | `/api/v1/patients/me/public-key` | Public X25519 key and optional `create_only` flag. Returns public registration confirmation and patient UUID. | `backend/app/api/v1/patients.py` |
| Main GET | `/api/v1/patients/me/test-orders` | Own sample and order status, specimen, order number, lab and date. | `backend/app/api/v1/patients.py` |
| Main or LAB GET | `/api/v1/patients/me/reports` | Own report list and capsule availability. LAB enriches version, hash, branch and signer names. | `backend/app/api/v1/patients.py`, `backend/app/booking/app.py` |
| Main or LAB GET | `/api/v1/patients/reports/{report_id}/encrypted` | Authorized report envelope, patient key capsule, signer material, report version and signer status if applicable. LAB requires a self-list match and patient capsule. | Same as report list |
| Main GET | `/api/v1/patients/me/medical-history` | Doctor-authored entries decrypted using existing authorized clinical service. | `backend/app/api/v1/clinical_entries.py` |
| Main GET | `/api/v1/consent/me`, `/api/v1/consent/me/history` | Patient's own grant details and bounded consent audit feed. | `backend/app/api/v1/consent.py` |
| Main POST | `/api/v1/consent/{consent_id}/approve`, `/reject`, `/revoke` | Approve optionally includes `clinical_access`. Patient ownership and transitions enforced. | `backend/app/api/v1/consent.py` |
| LAB GET | `/api/v1/lab-booking/directory` | `q, offset, limit`. Published verified branch profiles and catalog summaries. | `backend/app/booking/app.py` |
| LAB GET | `/api/v1/lab-booking/labs/{lab}/branches/{site}/catalog` | `day` query. Returns eligible dated offers. | `backend/app/booking/app.py`, `scheduling.py` |
| LAB POST | `/api/v1/lab-booking/labs/{lab}/branches/{site}/availability` | `Availability` day, codes, method, PIN. Returns total, collection fee, timezone and available slots. | `backend/app/booking/contracts.py`, `app.py` |
| LAB POST | `/api/v1/lab-booking/labs/{lab}/branches/{site}/bookings` | `Reserve` adds requested start, exact expected total, request UUID and required home address. Returns booking snapshot. | Same as availability |
| LAB GET | `/api/v1/lab-booking/me`, `/api/v1/lab-booking/me/notifications` | `offset`. Own appointment snapshots or events. | `backend/app/booking/app.py` |
| LAB POST | `/api/v1/lab-booking/labs/{lab}/branches/{site}/bookings/{booking}/cancel`, `/reschedule` | Reason, plus offset-aware new start for a move. Returns updated appointment. | `backend/app/booking/app.py`, `contracts.py` |
| PHR GET | `/phr/patients/{patient_id}/documents` | New owner-only metadata projection, `offset`, 25 rows per page. Authentication and patient UUID must match. | `backend/app/phr/documents.py` |
| PHR POST | `/phr/patients/{patient_id}/documents/upload` | Idempotency-Key header and JSON title, MIME and base64. Scans and stores under the active vault. Returns authoritative receipt. | `backend/app/phr/documents.py` |
| PHR POST | `/phr/patients/{patient_id}/documents/{document_id}/download-authorization` | Current session and document checks issue a 60-second one-use grant. | `backend/app/phr/documents.py` |
| PHR GET | `/phr/patients/{patient_id}/documents/{document_id}/download` | Bearer plus `X-Document-Token`. Bounded PDF, JPEG or PNG after scan, ownership, scope and current-session rechecks. | `backend/app/phr/documents.py` |

Main paths reuse the existing FastAPI deployment contract. LAB and PHR paths are enabled only for separately configured local debug origins. The changes add no migration or production router mount. See [test report](AAROGEN_ANDROID_003_TEST_REPORT.md) for executed coverage.

