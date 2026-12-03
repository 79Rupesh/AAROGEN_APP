# AAROGEN — Patient Portal Security (`PATIENT_PORTAL_SECURITY.md`)

1. **Authentication & Route Protection:**
   - All authenticated Patient Portal routes (`/patient` and `/patient/*` except `/patient/recover`) are wrapped in `ProtectedRoute` via `src/app/patient/layout.tsx`.
   - Sessions use HttpOnly cookies (`credentials: "include"`), `X-CSRF-Token` double-submit headers on `POST`/`PUT`/`PATCH`/`DELETE`, and a 15-minute inactivity auto-logout timer.
   - No JWTs, passwords, or private keys are stored in `localStorage`.

2. **Zero-Knowledge Report Decryption & Key Management:**
   - `PatientVaultPanel` and `PatientReportsView` preserve `src/lib/crypto.ts` and `src/lib/keystore.ts`.
   - `localStorage` stores ONLY the PBKDF2-SHA256 + AES-256-GCM encrypted vault envelope; the raw X25519 private key exists solely in active JavaScript memory while unlocked and is purged on Lock.
   - Every decrypted PDF undergoes SHA-256 digest verification (`computeBlobSha256Hex`) and Ed25519 signature verification (`verifyReportSignature`) over `metadata_payload`.

3. **Consent & Least-Privilege Sharing:**
   - Doctors listed in `/patient/doctors` never gain record access merely from listing.
   - Consent approvals, rejections, and revocations require explicit confirmation in `ManageDoctorAccess` and are enforced server-side.
   - `/patient/share-records` defaults to `SINGLE_ORDER` least-privilege sharing and requires explicit confirmation before calling `POST /consent`.

4. **QR & Health ID Privacy:**
   - `DigitalPatientCard` encodes only non-sensitive identity metadata (`v`, `type`, `pid`, `issuer`). No clinical data, diagnoses, tokens, or passwords are placed in QR payloads.
   - `/patient/health-id` never generates duplicate Health IDs and prevents direct editing of permanent identifiers.

5. **Health ID Recovery:**
   - `/patient/recover` delegates OTP dispatch, verification, rate limiting, and legal-name challenge strictly to backend endpoints (`/patients/otp/request`, `/patients/recover`).
