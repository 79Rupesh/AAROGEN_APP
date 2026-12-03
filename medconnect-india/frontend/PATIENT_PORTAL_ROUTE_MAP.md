# AAROGEN — Patient Portal Route Map (`PATIENT_PORTAL_ROUTE_MAP.md`)

| # | Route | Page File | Feature Component | Auth Guard |
|---|-------|-----------|-------------------|------------|
| 01 | `/patient` | `src/app/patient/page.tsx` | `PatientDashboardView` | `ProtectedRoute` (via `patient/layout.tsx`) |
| 02 | `/patient/profile` | `src/app/patient/profile/page.tsx` | `PatientProfileView` | `ProtectedRoute` |
| 03 | `/patient/health-id` | `src/app/patient/health-id/page.tsx` | `PatientHealthIdView` | `ProtectedRoute` |
| 04 | `/patient/digital-card` | `src/app/patient/digital-card/page.tsx` | `PatientDigitalCardView` | `ProtectedRoute` |
| 05 | `/patient/reports` | `src/app/patient/reports/page.tsx` | `PatientReportsView` | `ProtectedRoute` |
| 06 | `/patient/test-history` | `src/app/patient/test-history/page.tsx` | `PatientTestHistoryView` | `ProtectedRoute` |
| 07 | `/patient/medical-history` | `src/app/patient/medical-history/page.tsx` | `PatientMedicalHistoryView` | `ProtectedRoute` |
| 08 | `/patient/doctors` | `src/app/patient/doctors/page.tsx` | `PatientDoctorsView` | `ProtectedRoute` |
| 09 | `/patient/share-records` | `src/app/patient/share-records/page.tsx` | `PatientShareRecordsView` | `ProtectedRoute` |
| 10 | `/patient/consent` | `src/app/patient/consent/page.tsx` | `PatientConsentView` (`ManageDoctorAccess`) | `ProtectedRoute` |
| 11 | `/patient/notifications` | `src/app/patient/notifications/page.tsx` | `PatientNotificationsView` | `ProtectedRoute` |
| 12 | `/patient/security` | `src/app/patient/security/page.tsx` | `PatientSecurityView` | `ProtectedRoute` |
| 13 | `/patient/recover` | `src/app/patient/recover/page.tsx` | `PatientRecoverPage` | Public / Self-Service |
