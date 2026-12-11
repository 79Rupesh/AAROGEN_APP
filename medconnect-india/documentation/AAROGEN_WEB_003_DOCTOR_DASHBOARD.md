# AAROGEN — WEB-003 Doctor Dashboard

## 1. Implementation (`frontend-vite/src/pages/doctor/DoctorDashboardPage.tsx`)
- Consumes `GET /api/v1/doctors/me`, `GET /api/v1/doctors/reports`, `GET /api/v1/doctors/clinical-entries`, and `GET /api/v1/doctors/notifications`.
- Displays clinician name, specialization, clinic, NMC/HPR registration, `is_doctor_verified` badge (`Verified Clinician` vs `Verification Pending`), and `encryption_key` status (`X25519 Key vN` vs `No Active Vault Key`).
- Renders live counts (`counts.authorized_patients`, `counts.pending_requests`, `counts.shared_reports`, and recorded clinical entries) without fabricating appointments or statistics.
- Explicitly discloses that scheduled appointment slots are not yet exposed by the backend.
