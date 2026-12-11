# AAROGEN — WEB-002-HARDENING Audit

**Milestone:** `WEB-002-HARDENING` (Browser Keystore, Digital Health Card QR & Patient UX Hardening)  
**Date:** 2026-12-09

## 1. Inspected Baseline
- `frontend/src/lib/keystore.ts` (PBKDF2-HMAC-SHA256 `600,000` iterations + AES-256-GCM `EncryptedVaultEnvelope` `version: "1.0"`).
- `frontend/src/components/DigitalPatientCard.tsx` and `backend/app/services/patient_id_service.py` (`generate_qr_payload`).
- `backend/app/api/v1/patients.py` (`/card`, `/qr/resolve`, `/me/public-key`, `/recover`).
- `frontend-vite/src/lib/crypto/reportCrypto.ts`, `EncryptedReportViewerModal.tsx`, `PatientHealthCardPage.tsx`, `PatientProfilePage.tsx`, `AuthContext.tsx`.

## 2. Hardening Delivered
- Ported compatible PBKDF2/AES-GCM X25519 browser keystore (`frontend-vite/src/lib/crypto/keystore.ts`) with explicit lock/unlock, key rotation (`PUT /patients/me/public-key`), encrypted JSON backup/restore, and session-memory-only private key custody.
- Integrated keystore unlock/use into `EncryptedReportViewerModal.tsx`, `PatientProfilePage.tsx`, and `AuthContext.tsx`.
- Implemented strict backend QR payload validation (`frontend-vite/src/lib/qr/healthCardQr.ts`) and real scannable QR image rendering (`qrcode@^1.5.4`) on `PatientHealthCardPage.tsx` without fabricating payloads.
