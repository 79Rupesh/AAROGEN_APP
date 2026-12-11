# AAROGEN — WEB-003-VERIFY Security Report

## 1. Authentication, Role & Session Controls
- `ProtectedRoute` enforces `DOCTOR` role on `/doctor/*`.
- `POST /api/v1/doctors/profile/enroll` resets `is_doctor_verified = False` until external NMC/HPR review; unverified doctors are never marked verified and are blocked (`403`) from `/doctors/clinical-entries`, `/doctors/test-orders`, and `/doctors/reports/{id}/capsule`.
- HttpOnly cookies + `X-CSRF-Token` + 15-minute inactivity timeout; zero `localStorage` auth tokens.
- `AuthContext.logout()` and `selectVaultOwner()` scrub both patient and doctor in-memory keys.

## 2. Negative Security Tests Added (`web003VerifySecurity.test.tsx`)
- Cross-patient isolation (`consent-a` vs `consent-b`) & `403` cross-doctor/unauthorized report capsule denial.
- `EXPIRED` and `REVOKED` consent state display & `401` session revocation handling.
- Fail-closed rejection of tampered Ed25519 signature, corrupted SHA-256 digest, and `REVOKED` doctor encryption key.
- Duplicate consultation submission guard (`submitting` lock) and `500 Audit persistence failure` surfacing.
