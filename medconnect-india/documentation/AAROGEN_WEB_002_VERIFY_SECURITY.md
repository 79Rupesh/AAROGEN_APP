# AAROGEN — WEB-002-VERIFY Security Assessment

## 1. Patient Identity & Access Control
- Patient identity is derived exclusively from `GET /api/v1/auth/me` (`HttpOnly` cookie session); no `localStorage` tokens are used.
- Permanent 14-digit Health ID is displayed as a non-secret intake identifier and never used as an authentication credential.
- `ProtectedRoute` redirects non-patient staff/doctors without `global_patient_id` away from `/patient/*` to their operational portal.
- `401` session revocation clears CSRF state and blocks protected views with explicit session-expired messaging.

## 2. Consent Security
- `ConsentControls` supports both backend `"ACTIVE"` and `"APPROVED"` states, checks `expires_at` client-side so expired consents render as `"EXPIRED"` without active controls, and never marks consent granted before backend `POST /consent/{id}/approve` confirmation.
- Failed consent mutations display `ErrorState` and never show false success messages.
