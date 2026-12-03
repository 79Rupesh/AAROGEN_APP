# AAROGEN — Doctor Portal API Integration (`DOCTOR_PORTAL_API_INTEGRATION.md`)

## 1. Integrated Backend APIs

| Feature | Method & Path | Consumer |
|---------|---------------|----------|
| Doctor Overview & Counts | `GET /api/v1/doctors/me` | `useDoctorPortalData.ts` |
| Enroll / Update Credentials | `POST /api/v1/doctors/profile/enroll` | `DoctorProfileView.tsx` |
| X25519 Key PoP Challenge | `POST /api/v1/doctors/encryption-key/challenge` | `DoctorVaultPanel.tsx` |
| X25519 Key Enroll / Rotate | `POST /api/v1/doctors/encryption-key` | `DoctorVaultPanel.tsx` |
| X25519 Key Revoke | `POST /api/v1/doctors/encryption-key/revoke` | `DoctorVaultPanel.tsx` |
| Active Laboratories | `GET /api/v1/doctors/laboratories` | `DoctorPatientRequestsView.tsx`, `DoctorTestOrdersView.tsx` |
| Laboratory Test Catalog | `GET /api/v1/laboratories/{id}/catalog` | `DoctorTestOrdersView.tsx` |
| Create Consent Request | `POST /api/v1/doctors/consent-requests` | `DoctorPatientRequestsView.tsx` |
| List Consent Requests | `GET /api/v1/doctors/consent-requests` | `useDoctorPortalData.ts` |
| Authorized Patients | `GET /api/v1/doctors/patients` | `useDoctorPortalData.ts` |
| Authorized Reports | `GET /api/v1/doctors/reports` | `useDoctorPortalData.ts` |
| Encrypted Report Bundle | `GET /api/v1/doctors/reports/{id}/encrypted` | `DoctorReportsView.tsx` |
| Doctor Notifications | `GET /api/v1/doctors/notifications` | `useDoctorPortalData.ts` |
| Password Reset Request | `POST /api/v1/auth/password-reset/request` | `DoctorSettingsView.tsx` |

## 2. Missing Backend APIs (Honest Unavailable States Rendered)

1. `PUT /api/v1/doctors/profile/details` & `POST /api/v1/doctors/profile/photo`
2. `POST /api/v1/doctors/verification/documents` & `GET /api/v1/doctors/verification/status`
3. `GET /api/v1/doctors/patients/search` (pre-consent lookup intentionally omitted to prevent enumeration)
4. `GET / POST /api/v1/doctors/consultations`
5. `GET / POST /api/v1/doctors/clinical-notes`
6. `GET / POST /api/v1/doctors/diagnoses`
7. `GET / POST /api/v1/doctors/prescriptions`
8. `GET / POST /api/v1/doctors/test-orders`
9. `PATCH /api/v1/doctors/notifications/{id}/read`
10. `GET /api/v1/auth/sessions` & `DELETE /api/v1/auth/sessions/{id}`
