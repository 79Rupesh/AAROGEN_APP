# AAROGEN — WEB-001 API Integration

## 1. Mounted Production Endpoints (`/api/v1/*`)
- **Auth:** `/auth/login`, `/auth/logout`, `/auth/me`, `/auth/register`, `/auth/refresh`, `/auth/password-reset/request`, `/auth/password-reset/confirm`.
- **Patient:** `/patients/card`, `/patients/me/reports`, `/patients/reports/{id}/encrypted`, `/patients/me/public-key`, `/patients/lookup`, `/patients/qr/resolve`, `/patients/otp/request`, `/patients/otp/verify`, `/patients/register`, `/patients/recover`.
- **Consent:** `/consent`, `/consent/me`, `/consent/me/history`, `/consent/{id}/approve`, `/consent/{id}/reject`, `/consent/{id}/revoke`, `/consent/{id}/capsules`.
- **Doctor:** `/doctors/me`, `/doctors/profile/enroll`, `/doctors/encryption-key/*`, `/doctors/laboratories`, `/doctors/consent-requests`, `/doctors/patients`, `/doctors/reports`, `/doctors/notifications`.
- **Laboratory:** `/laboratories`, `/laboratories/{id}/catalog`, `/laboratories/{id}/members`, `/laboratories/{id}/orders`, `/laboratories/{id}/samples/{barcode}/collect`, `/laboratories/{id}/results/{ingest,review,verify}`, `/laboratories/{id}/reports/sign`, `/laboratories/{id}/reagents`, `/laboratories/{id}/resources`, `/laboratories/{id}/qc/{lots,runs}`.

## 2. Unmounted / Planned Contracts (Not Fabricated)
- **PHR-001 Longitudinal Timeline & Documents:** `endpoints.phrSandboxPlanned` (`/phr/patients/{id}/timeline`, `/documents`, `/access-history`) is implemented in sandbox only and not mounted in the production FastAPI router. `PatientTimelineView` handles `404`/`501` gracefully with an explicit status notice.
- **BRANCH-002 Branch Governance:** Production branch-management endpoints remain disabled pending cutover approval; `/lab/governance` discloses this honestly.
- **Doctor Clinical Encounter / E-Prescription Creation:** Documented as awaiting backend route mounting in `DoctorPortal`.
