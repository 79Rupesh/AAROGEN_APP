# AAROGEN — WEB-003 API Integration Matrix

| Method | Exact URL | Auth / Role | Source Backend | Notes |
| --- | --- | --- | --- | --- |
| `GET` | `/api/v1/doctors/me` | Cookie + Doctor | `doctors.py` | Profile, `is_doctor_verified`, `encryption_key`, `counts` |
| `POST` | `/api/v1/doctors/profile/enroll` | Cookie + CSRF + Doctor | `doctors.py` | Updates NMC/specialization/clinic; resets verified=false |
| `POST` | `/api/v1/doctors/encryption-key/challenge` | Cookie + CSRF + Doctor | `doctors.py` | Issues X25519 PoP challenge |
| `POST` | `/api/v1/doctors/encryption-key` | Cookie + CSRF + Doctor | `doctors.py` | Verifies `pop_mac_b64` & enrolls/rotates key |
| `POST` | `/api/v1/doctors/encryption-key/revoke` | Cookie + CSRF + Doctor | `doctors.py` | Revokes active doctor X25519 key |
| `GET` | `/api/v1/doctors/laboratories` | Cookie + Doctor | `doctors.py` | Lists active labs for consent requests |
| `POST` | `/api/v1/doctors/consent-requests` | Cookie + CSRF + Doctor | `doctors.py` | Submits `PENDING` consent request |
| `GET` | `/api/v1/doctors/consent-requests` | Cookie + Doctor | `doctors.py` | Lists requests (`PROTECTED-UNTIL-APPROVED` when inactive) |
| `GET` | `/api/v1/doctors/patients` | Cookie + Doctor | `doctors.py` | Active non-expired consents only |
| `GET` | `/api/v1/doctors/reports` | Cookie + Doctor | `doctors.py` | Authorized signed reports |
| `GET` | `/api/v1/doctors/reports/{id}/capsule` | Cookie + Verified Doctor | `doctors.py` | Fail-closed re-encrypted capsule + Ed25519 signature |
| `GET` | `/api/v1/doctors/notifications` | Cookie + Doctor | `doctors.py` | Consent audit notifications |
| `POST`/`GET` | `/api/v1/doctors/clinical-entries` | Cookie + CSRF + Verified Doctor + `FULL_HISTORY` | `clinical_entries.py` | Append-only Consultation, Clinical note, Diagnosis, Prescription |
| `GET` | `/api/v1/doctors/consents/{id}/catalog` | Cookie + Verified Doctor + `FULL_HISTORY` | `clinical_entries.py` | Active lab test catalog (`id`, `name`, `test_code`) |
| `POST` | `/api/v1/doctors/test-orders` | Cookie + CSRF + Verified Doctor + `FULL_HISTORY` | `clinical_entries.py` | Places diagnostic test order |
| `GET` | `/api/v1/patients/lookup?query=...` | Cookie + Authorized | `patients.py` | Health ID identity confirmation |
