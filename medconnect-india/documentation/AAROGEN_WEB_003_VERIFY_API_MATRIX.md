# AAROGEN — WEB-003-VERIFY API Verification Matrix

| Frontend Call | Backend Route (`router.py`) | Parity Status | Notes |
| --- | --- | --- | --- |
| `GET /doctors/me` | `doctors.py:316` | Verified | Profile, `is_doctor_verified`, `encryption_key`, `counts` |
| `POST /doctors/profile/enroll` | `doctors.py:103` | Verified | Sets `is_doctor_verified=False` |
| `POST /doctors/encryption-key/challenge` | `doctors.py:139` | Verified | Single-use PoP challenge |
| `POST /doctors/encryption-key` | `doctors.py:179` | Verified | Verifies `pop_mac_b64` |
| `POST /doctors/encryption-key/revoke` | `doctors.py:269` | Verified | Revokes active key & bound capsules |
| `GET /doctors/laboratories` | `doctors.py:394` | Verified | Active labs list |
| `POST`/`GET /doctors/consent-requests` | `doctors.py:410,507` | Verified | Masks inactive patient identity |
| `GET /doctors/patients` | `doctors.py:546` | Verified | Active non-expired consents only |
| `GET /doctors/reports` | `doctors.py:588` | Verified | Signed reports in consent scope |
| `GET /doctors/reports/{id}/capsule` | `doctors.py:825` | Verified | Fail-closed capsule + Ed25519 sig |
| `GET /doctors/notifications` | `doctors.py:859` | Verified | Consent audit events |
| `POST`/`GET /doctors/clinical-entries` | `clinical_entries.py:107,169` | Verified | Append-only clinical writer/reader |
| `GET /doctors/consents/{id}/catalog` | `clinical_entries.py:180` | Verified | Returns `id`, `name`, `test_code` (no pricing/branches) |
| `POST /doctors/test-orders` | `clinical_entries.py:196` | Verified | Places diagnostic order |
| `GET /patients/lookup?query=...` | `patients.py:220` (`POST /lookup`) | **Mismatch** | Backend is `POST` phone lookup restricted to `is_lab_staff` |
