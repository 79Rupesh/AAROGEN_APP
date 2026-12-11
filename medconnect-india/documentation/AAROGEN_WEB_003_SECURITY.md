# AAROGEN — WEB-003 Doctor Portal Security

## 1. Authentication, Verification & Route Isolation
- `ProtectedRoute` restricts `/doctor/*` to `DOCTOR` accounts (`is_doctor` / `account_type === "DOCTOR"`).
- `DoctorSettingsPage.tsx` calls `POST /api/v1/doctors/profile/enroll`, which resets `is_doctor_verified = false` until external NMC/HPR verification; unverified doctors are never marked verified.
- Zero `localStorage` auth tokens (HttpOnly cookies + `X-CSRF-Token` + 15-minute inactivity logout).

## 2. Doctor X25519 Keystore & Proof-of-Possession
- `frontend-vite/src/lib/crypto/keystore.ts` implements `createDoctorVault`, `unlockDoctorVault`, `lockDoctorVault`, `saveDoctorVaultToStorage`, `loadDoctorVaultFromStorage`, `exportVaultJson`, and `importVaultJson` (`PBKDF2-HMAC-SHA256` 600,000 iterations + `AES-256-GCM`).
- `computeDoctorKeyPopMac` in `reportCrypto.ts` matches `backend/app/core/crypto.py` (`HKDF-SHA256` info `"medconnect-doctor-key-pop"`, `HMAC-SHA256`) for `POST /doctors/encryption-key/challenge` -> `POST /doctors/encryption-key` enrollment/rotation and `POST /doctors/encryption-key/revoke`.
- `AuthContext.logout()` and `selectVaultOwner()` scrub both patient and doctor in-memory keys.
