# AAROGEN — Doctor Portal Security (`DOCTOR_PORTAL_SECURITY.md`)

1. **Route Protection & Session Security:**
   - All `/dashboard/doctor/*` routes are wrapped in `ProtectedRoute` via `src/app/dashboard/doctor/layout.tsx`.
   - Uses HttpOnly cookies, `X-CSRF-Token` double-submit headers, and 15-minute inactivity auto-logout.
2. **Authoritative Doctor Verification:**
   - `is_doctor_verified` is read strictly from `GET /doctors/me`. Editing NMC/specialization/clinic credentials via `POST /doctors/profile/enroll` resets `is_doctor_verified` to `false` server-side until external NMC/HPR verification.
3. **Patient Consent & Anti-Enumeration:**
   - Submitting a consent request creates a `PENDING` grant and never exposes medical records until patient approval.
   - `DoctorFindPatientView` checks only existing doctor-patient relationships and never enumerates unconsented patient identities.
   - Expired and revoked consents are excluded by the backend from `/doctors/patients` and `/doctors/reports`.
4. **Zero-Knowledge Report Decryption:**
   - Doctor X25519 keys are enrolled with server-verified Proof-of-Possession (`computeDoctorKeyPopMac`) and stored only as PBKDF2-SHA256 + AES-256-GCM encrypted vault envelopes in `localStorage`.
   - Decrypted PDFs require valid `re_encrypted_key_capsule` (`aad_context` bound), SHA-256 digest match, and Ed25519 signature verification.
5. **Immutable Audit History:**
   - `DoctorAccessHistoryView` is strictly read-only and displays only the authenticated doctor's own consent and audit records.
