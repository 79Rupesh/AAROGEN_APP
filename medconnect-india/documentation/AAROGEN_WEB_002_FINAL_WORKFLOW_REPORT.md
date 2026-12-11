# AAROGEN — WEB-002-FINAL-VERIFY Workflow Report

| # | Workflow Step | Implementation Status | Evidence / Notes |
| --- | --- | --- | --- |
| 1 | Patient registration & login | Complete | `RegisterPage.tsx`, `LoginPage.tsx`, `/auth/register`, `/auth/login` |
| 2 | Session validation | Complete | `AuthContext.tsx` (`/auth/me`, cookie + CSRF + 15-min inactivity guard) |
| 3 | Permanent 14-digit Health ID display | Complete | `PatientDashboardPage.tsx`, `PatientHealthCardPage.tsx`, `PatientProfilePage.tsx` |
| 4 | Digital Health Card & QR resolution | Partial | Displays `permanent_patient_id` & `qr_payload` status (`/patients/card`); renders static `<QrCode>` icon rather than scannable QR SVG/canvas |
| 5 | Patient dashboard | Complete | `PatientDashboardPage.tsx` aggregates card, reports, consents, clinical entries, orders, access history without fabricated stats |
| 6 | Medical timeline | Partial (Fallback Active) | `PatientTimelinePage.tsx` queries `/phr/patients/{id}/timeline`; on `404`/`501` shows status notice and merges mounted `/patients/me/reports` + `/patients/me/medical-history` |
| 7 | Lab reports | Complete (Mounted Encrypted Flow) | `PatientLabReportsPage.tsx` + `EncryptedReportViewerModal.tsx` decrypt `/patients/reports/{id}/encrypted` in-browser; VAULT-002 fallback waits on router mount |
| 8 | Prescriptions | Complete | `PatientPrescriptionsPage.tsx` renders `/patients/me/medical-history` clinician entries |
| 9 | Historical document upload | Blocked by Backend | `PatientDocumentsPage.tsx` validates MIME/10MB and posts to unmounted `/phr/patients/{id}/documents/upload` (`404`/`501` handled) |
| 10 | Document verification status | Complete | `VerificationStatusBadge.tsx` + `LabReportCard.tsx` distinguish `VERIFIED`, `UNVERIFIED`, `PENDING`, `REJECTED`, `AMENDED` |
| 11 | Secure medical document viewing | Partial | Encrypted reports work via `EncryptedReportViewerModal.tsx`; VAULT-002 download grants (`/phr/patients/{id}/documents/{doc_id}/download*`) await router mount |
| 12 | Consent grant and revocation | Complete | `PatientConsentPage.tsx` + `ConsentControls.tsx` (`approve`, `reject`, `revoke` via `/consent/*`) |
| 13 | Access history | Complete | `PatientAccessHistoryPage.tsx` (`/consent/me/history`) |
| 14 | Profile and account security | Partial | `PatientProfilePage.tsx` updates phone/address/emergency contact (`PUT /patients/me/profile`); lacks returning-patient browser keystore backup/recovery |
| 15 | Test booking | Partial (Backend Limited) | `PatientBookingPage.tsx` supports lab selection, backend catalog pricing, `POST /patients/me/booking/{lab_id}`, and order history; explicitly notes missing `LAB-002` time slots & home collection |
| 16 | Logout & session revocation | Complete | `AuthContext.tsx` calls `POST /auth/logout`, clears `csrf_token`, clears user state |
