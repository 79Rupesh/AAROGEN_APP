# AAROGEN — Patient Portal API Integration (`PATIENT_PORTAL_API_INTEGRATION.md`)

## 1. Integrated Backend APIs (Live & Verified Contracts)

| Feature | Method & Path | Consumer |
|---------|---------------|----------|
| Session Identity | `GET /api/v1/auth/me` | `auth-context.tsx` |
| Password Reset Request | `POST /api/v1/auth/password-reset/request` | `PatientSecurityView.tsx` |
| Password Reset Confirm | `POST /api/v1/auth/password-reset/confirm` | `patient.service.ts` |
| Digital Health Card & ID | `GET /api/v1/patients/card` | `usePatientPortalData.ts` |
| Patient Public Key | `PUT /api/v1/patients/me/public-key` | `PatientVaultPanel.tsx` |
| Reports List | `GET /api/v1/patients/me/reports` | `usePatientPortalData.ts` |
| Encrypted Report Bundle | `GET /api/v1/patients/reports/{report_id}/encrypted` | `PatientReportsView.tsx`, `ManageDoctorAccess.tsx` |
| Demo Report Generator | `POST /api/v1/patients/demo-generate-report` | `PatientReportsView.tsx` |
| OTP Request & Recovery | `POST /api/v1/patients/otp/request`, `POST /api/v1/patients/recover` | `src/app/patient/recover/page.tsx` |
| Consent List & History | `GET /api/v1/consent/me`, `GET /api/v1/consent/me/history` | `usePatientPortalData.ts`, `ManageDoctorAccess.tsx` |
| Create Consent | `POST /api/v1/consent` | `PatientShareRecordsView.tsx` |
| Approve / Reject / Revoke | `POST /api/v1/consent/{id}/approve|reject|revoke` | `ManageDoctorAccess.tsx` |
| Upload Doctor Key Capsules | `POST /api/v1/consent/{id}/capsules` | `ManageDoctorAccess.tsx` |
| Laboratories List | `GET /api/v1/laboratories` | `PatientShareRecordsView.tsx` |

## 2. Missing Backend APIs (Honest Unavailable States Rendered)

1. **Profile Update & Photo Upload (`PUT /api/v1/patients/me/profile`, `POST /api/v1/patients/me/photo`):** Required for editing DOB, gender, address, emergency contact, and avatar in `/patient/profile`.
2. **In-Progress Test Orders (`GET /api/v1/patients/me/test-orders`):** Required for pre-publication sample collection/processing stages in `/patient/test-history`.
3. **Clinical Medical History (`GET /api/v1/patients/me/medical-history`):** Required for Diagnoses, Allergies, Medical Conditions, Prescriptions, and Consultations in `/patient/medical-history`.
4. **Verified Doctor Directory & Direct Doctor Share (`GET /api/v1/doctors/directory`, `POST /api/v1/consent/doctor-share`):** Required for patient-initiated doctor search & sharing in `/patient/share-records`.
5. **Persistent Notifications (`GET /api/v1/patients/me/notifications`, `PATCH /api/v1/patients/me/notifications/{id}/read`):** Required to persist read/unread notification state across devices.
6. **Multi-Device Sessions & Login History (`GET /api/v1/auth/sessions`, `DELETE /api/v1/auth/sessions/{id}`, `GET /api/v1/auth/login-history`):** Required for session termination and login audit logs in `/patient/security`.
