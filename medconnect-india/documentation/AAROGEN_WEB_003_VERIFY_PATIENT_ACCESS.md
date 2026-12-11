# AAROGEN — WEB-003-VERIFY Patient Access & Consent

- **Active Consents (`GET /api/v1/doctors/patients`):** Returns only `ConsentGrant` rows where `requesting_doctor_user_id == current_user.id`, `status == ACTIVE`, and `expires_at > now`.
- **Consent Requests (`POST` / `GET /api/v1/doctors/consent-requests`):** Doctor submits `PENDING` request; patient identity remains masked (`PROTECTED-UNTIL-APPROVED`) until patient approves. Doctors cannot approve or grant consent on behalf of patients.
- **Health ID Lookup Gap:** `DoctorPatientsPage.tsx` calls `GET /patients/lookup?query=...`, which does not match `patients.py` (`POST /patients/lookup` is `is_lab_staff`-only phone lookup). Health ID alone never grants medical record access.
- **QR Resolution (`POST /api/v1/patients/qr/resolve`):** Restricted to `is_lab_staff`; doctors cannot resolve intake QRs without lab staff membership.
