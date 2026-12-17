# AAROGEN CLINICAL-004 — API Contract Matrix

All routes under `/api/v1` (`backend/app/api/v1/clinical_004.py`):

| Method | Route | Auth & Authorization | Purpose |
| --- | --- | --- | --- |
| `POST` | `/doctors/consultations` | `require_doctor_session` + `authorized_grant` | Create `DRAFT` consultation (idempotent via `request_id`) |
| `GET` | `/doctors/consultations` | `require_doctor_session` + verified doctor | List doctor's consultations (bounded `offset`/`limit`) |
| `GET` | `/doctors/consultations/{id}` | `require_doctor_session` + `authorized_grant` | Fetch single consultation |
| `PUT` | `/doctors/consultations/{id}` | `require_doctor_session` + `authorized_grant` | Update `DRAFT` (`expected_version` optimistic lock) |
| `POST` | `/doctors/consultations/{id}/finalize` | `require_doctor_session` + `authorized_grant` | Finalize `DRAFT` -> `FINALIZED` (immutable) |
| `POST` | `/doctors/consultations/{id}/discard` | `require_doctor_session` + `authorized_grant` | Discard `DRAFT` -> `CANCELLED` |
| `POST` | `/doctors/consultations/{id}/amend` | `require_doctor_session` + `authorized_grant` | Amend `FINALIZED` -> new `v+1`, prior marked `AMENDED` |
| `GET` | `/patients/me/consultations` | `get_current_user` | Patient views `FINALIZED`/`AMENDED` consultations |
| `POST` | `/doctors/signing-keys/challenge` | `require_doctor_session` + verified doctor | Issue 5-minute HMAC challenge for Ed25519 key |
| `POST` | `/doctors/signing-keys/enroll` | `require_doctor_session` + verified doctor | Verify Ed25519 PoP & activate key (rotates prior) |
| `GET` | `/doctors/signing-keys` | `require_doctor_session` | List doctor's Ed25519 signing keys |
| `POST` | `/doctors/signing-keys/{id}/revoke` | `require_doctor_session` | Revoke signing key with mandatory reason |
| `POST` | `/doctors/prescriptions` | `require_doctor_session` + `authorized_grant` | Create `DRAFT` prescription |
| `PUT` | `/doctors/prescriptions/{id}` | `require_doctor_session` + `authorized_grant` | Update `DRAFT` prescription (`expected_version`) |
| `GET` | `/doctors/prescriptions` | `require_doctor_session` + verified doctor | List doctor's prescriptions |
| `POST` | `/doctors/prescriptions/{id}/prepare-issue` | `require_doctor_session` + `authorized_grant` | Render ReportLab PDF, compute `pdf_sha256` & canonical payload |
| `POST` | `/doctors/prescriptions/{id}/issue` | `require_doctor_session` + `authorized_grant` | Verify Ed25519 signature -> `SIGNED` (or explicit `UNSIGNED_ISSUED`) |
| `POST` | `/doctors/prescriptions/{id}/amend` | `require_doctor_session` + `authorized_grant` | Create `v+1` amendment draft |
| `GET` | `/doctors/prescriptions/{id}/pdf` | `require_doctor_session` + `authorized_grant` | Live signature/digest check + PDF bytes |
| `GET` | `/patients/me/prescriptions` | `get_current_user` | Patient views issued/amended prescriptions |
| `GET` | `/patients/me/prescriptions/{id}/pdf` | `get_current_user` | Patient views verified PDF |
| `GET` | `/prescriptions/verify/{code}` | Rate-limited (`30/min/IP`) | Minimal-data QR verification (zero PHI) |
| `POST` | `/doctors/availability` | `require_doctor_session` + verified doctor | Publish timezone-aware slot (overlap rejected `409`) |
| `GET` | `/doctors/availability` | `require_doctor_session` | Doctor views own slots |
| `GET` | `/doctors/{id}/availability` | `get_current_user` | Patient views `AVAILABLE` future slots |
| `POST` | `/appointments/doctors` | `get_current_user` (patient) | Atomic slot reservation (`FOR UPDATE` + partial unique index) |
| `GET` | `/patients/me/appointments` | `get_current_user` (patient) | Patient views appointments |
| `GET` | `/doctors/appointments` | `require_doctor_session` | Doctor views appointments |
| `POST` | `/appointments/doctors/{id}/cancel` | `get_current_user` (owner patient or doctor) | Cancel `CONFIRMED` appointment with reason |
| `POST` | `/appointments/doctors/{id}/reschedule` | `get_current_user` (owner patient or doctor) | Atomically move to `new_slot_id` |
