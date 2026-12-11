# AAROGEN — WEB-002-VERIFY API Matrix

| Endpoint | Backend Status | Frontend Consumer | Parity Status |
| --- | --- | --- | --- |
| `GET /api/v1/auth/me`, `POST /auth/{login,logout,refresh,register}` | Mounted (`auth.py`) | `AuthContext.tsx`, `client.ts` | Verified |
| `GET/PUT /api/v1/patients/me/profile` | Mounted (`patients.py`) | `PatientProfilePage.tsx` | Verified |
| `GET /api/v1/patients/card` | Mounted (`patients.py`) | `PatientHealthCardPage.tsx`, `PatientDashboardPage.tsx` | Fixed (`permanent_patient_id`) |
| `GET /api/v1/patients/me/reports` | Mounted (`patients.py`) | `PatientLabReportsPage.tsx`, `PatientTimelinePage.tsx` | Fixed (`report_id`, `test_title`, `reported_at`, `has_patient_capsule`) |
| `GET /api/v1/patients/me/medical-history` | Mounted (`clinical_entries.py`) | `PatientPrescriptionsPage.tsx`, `PatientTimelinePage.tsx` | Fixed (`doctor`, `details`) |
| `GET /api/v1/patients/me/test-orders` | Mounted (`patients.py`) | `PatientBookingPage.tsx`, `PatientDashboardPage.tsx` | Fixed (`order_status`) |
| `GET/POST /api/v1/patients/me/booking/{lab_id}` | Mounted (`billing.py`) | `PatientBookingPage.tsx` | Verified |
| `GET /api/v1/consent/me`, `GET /consent/me/history`, `POST /consent/{id}/{approve,reject,revoke}` | Mounted (`consent.py`) | `PatientConsentPage.tsx`, `ConsentControls.tsx` | Fixed (`ACTIVE`, `created_at`, `event_type`) |
| `GET /phr/patients/{id}/timeline`, `POST .../documents/upload`, `POST .../download-authorization`, `GET .../download` | **Sandbox Only** (`backend/app/phr/`) | `PatientTimelinePage.tsx`, `PatientDocumentsPage.tsx`, `SecureDocumentViewerModal.tsx` | Blocked by backend mount (404/501 handled gracefully) |
| Appointment slots & home collection | **Missing** | `PatientBookingPage.tsx` | Disclosed as unavailable (`LAB-002` pending) |
