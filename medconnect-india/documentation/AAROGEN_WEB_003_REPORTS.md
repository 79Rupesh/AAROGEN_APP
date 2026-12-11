# AAROGEN — WEB-003 Authorized Reports & Viewer

## 1. Implementation (`DoctorReportsPage.tsx`, `DoctorRecordsPage.tsx`, `DoctorEncryptedReportModal.tsx`)
- Lists final signed diagnostic reports within active consent scope via `GET /api/v1/doctors/reports` (unreleased reports are excluded by the backend).
- Fetches fail-closed re-encrypted doctor capsules via `GET /api/v1/doctors/reports/{report_id}/capsule`.
- Decrypts in-browser using `verifyAndDecryptReportBundle` (`X25519` + `HKDF-SHA256` + `AES-256-GCM` + `Ed25519` pathologist signature + `SHA-256` PDF digest verification) with unlocked doctor keystore (`getActiveDoctorPrivateKey` / `unlockDoctorVault`) or pasted key fallback.
- Revokes `URL.createObjectURL` on modal close/unmount and zeroes transient private key buffers in `finally`.
