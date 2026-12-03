# AAROGEN — Doctor Portal Component Guide (`DOCTOR_PORTAL_COMPONENT_GUIDE.md`)

- `DoctorPortalHeader.tsx`: Standardized breadcrumb (`Doctor Portal > Current Page`), title, subtitle, and action slot.
- `DoctorVaultPanel.tsx`: Doctor X25519 vault manager (Create/Rotate with Proof-of-Possession challenge/MAC, Unlock into memory, Lock & purge memory, Revoke active key).
- `DoctorDashboardView.tsx`: Module 01 central overview (welcome banner, authoritative verification badge, NMC/specialization summary, 4 real-data KPI cards, Quick Actions, Recent Authorized Reports, Patients/Requests/Notifications preview, and honest clinical module status cards).
- `DoctorProfileView.tsx`: Module 02 credential enrollment (`POST /doctors/profile/enroll`), `DoctorVaultPanel`, and `UnavailableBanner` for unimplemented photo/extended profile endpoints.
- `DoctorVerificationView.tsx`: Module 03 authoritative `is_doctor_verified` status display and `UnavailableBanner` for verification document uploads.
- `DoctorPatientsView.tsx`: Module 04 searchable/filterable roster of patients with active, unexpired consent grants.
- `DoctorFindPatientView.tsx`: Module 05 Health ID relationship checker (prevents unauthorized patient enumeration; links directly to consent request creation).
- `DoctorPatientRequestsView.tsx`: Module 06 consent request builder (`POST /doctors/consent-requests`) and status-filterable sent requests list.
- `DoctorConsultationsView.tsx`: Module 07 consultation form + history layout with honest `UnavailableBanner` for pending backend API.
- `DoctorClinicalNotesView.tsx`: Module 08 clinical observation/assessment form with honest `UnavailableBanner`.
- `DoctorDiagnosisView.tsx`: Module 09 clinician-authored diagnosis form with honest `UnavailableBanner`.
- `DoctorPrescriptionsView.tsx`: Module 10 multi-medicine prescription builder & validator with honest `UnavailableBanner`.
- `DoctorTestOrdersView.tsx`: Module 11 live laboratory & test catalog selector (`GET /doctors/laboratories`, `GET /laboratories/{id}/catalog`) + honest `UnavailableBanner` for order submission.
- `DoctorReportsView.tsx`: Module 12 searchable/filterable authorized reports + `DoctorVaultPanel` + browser-side AES-256-GCM (`aad_context`) decryption + SHA-256 & Ed25519 verification + PDF viewer/download.
- `DoctorNotificationsView.tsx`: Module 13 live consent audit notifications (`GET /doctors/notifications`) with category filter and session-local read state.
- `DoctorAccessHistoryView.tsx`: Module 14a read-only, append-only consent & access audit table.
- `DoctorSettingsView.tsx`: Module 14b password reset (`POST /auth/password-reset/request`), session security summary, `DoctorVaultPanel`, and `UnavailableBanner` for multi-device sessions.
