# AAROGEN PHR-001 — API Design (`backend/app/phr/app.py`)

All endpoints authenticate via `Authorization: Bearer <JWT>` (`decode_access_token` + active `User` check) and enforce server-side patient ownership or active `PHRConsentGrant`:

| Method & Path | Purpose | Authorization |
|---|---|---|
| `GET /phr/patients/{patient_id}/timeline` | Paginated chronological timeline (`category`, `limit`, `offset`) | Patient owner or active `FULL_TIMELINE` consent |
| `GET /phr/patients/{patient_id}/records/{record_id}` | Record details + append-only version history | Patient owner or matching `FULL_TIMELINE`/`SINGLE_RECORD` consent |
| `POST /phr/patients/{patient_id}/documents/upload` | Patient historical document upload (marked `UNVERIFIED`) | Verified patient owner (`actor.global_patient_id == patient_id`) |
| `GET /phr/patients/{patient_id}/documents/{document_id}/download` | Decrypt & verify SHA-256 object (`Cache-Control: no-store`) | Patient owner or active consent |
| `POST /phr/patients/{patient_id}/records/laboratory` | Link released/signed `DiagnosticReport` (`409` on draft/unreleased) | Active `PATHOLOGIST` or `LAB_ADMIN` in `laboratory_id` |
| `POST /phr/patients/{patient_id}/records/doctor` | Create or amend doctor-originated clinical record | `User.is_doctor` + active patient consent |
| `POST /phr/patients/{patient_id}/consents` | Grant scoped, time-bound PHR consent | Verified patient owner |
| `POST /phr/patients/{patient_id}/consents/{consent_id}/revoke` | Withdraw consent immediately | Verified patient owner |
| `POST /phr/patients/{patient_id}/records/{record_id}/verify` | Verify/reject `UNVERIFIED` patient-uploaded record | Authorized clinician with active consent |
| `GET /phr/patients/{patient_id}/access-history` | Retrieve record access & consent audit history | Verified patient owner |
