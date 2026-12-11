# AAROGEN — WEB-003-FIX Consent Workflow

- **Request Creation (`POST /doctors/consent-requests`):** Returns `201` with `status: "PENDING"` only after backend validation and audit logging (`DOCTOR_CONSENT_REQUESTED`).
- **Pending / Rejected / Revoked / Expired States (`GET /doctors/consent-requests`):** Patient identity remains masked (`PROTECTED-UNTIL-APPROVED`) unless `status === "ACTIVE"` and `expires_at > now`.
- **Active Access (`GET /doctors/patients`):** Only active, non-expired consents appear in authorized patient lists and `DoctorRecordsPage.tsx` workspace.
- **Server-Side Authority:** Doctors cannot approve or grant consent on behalf of patients; missing, expired, or revoked consents are denied server-side (`403`).
