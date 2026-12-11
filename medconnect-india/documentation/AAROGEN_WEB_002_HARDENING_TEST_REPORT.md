# AAROGEN — WEB-002-HARDENING Test Report

## 1. `frontend-vite/` Regression Suite
Command: `npm run typecheck; npm run lint; npm run build; npm test`
- `npm run typecheck` (`tsc --noEmit`): **Passed (`exit code 0`)**
- `npm run lint` (`eslint .`): **Passed (`exit code 0`, 0 errors, 0 warnings)**
- `npm run build` (`tsc -b && vite build`): **Passed (`exit code 0`, `1699 modules transformed`, `dist/assets/index-DANYjXX7.js 445.85 kB`, `26.18s`)**
- `npm test` (`vitest run`): **Passed (`exit code 0`, `Test Files 8 passed (8)`, `Tests 39 passed (39)`, `19.31s`)**, including 8 new tests in `src/test/web002HardeningKeystoreQr.test.tsx`:
  - Valid PBKDF2/AES-GCM X25519 keystore create/lock/unlock + no plaintext private key in `localStorage`.
  - Wrong passphrase rejection.
  - Malformed encrypted keystore rejection.
  - Missing key & revoked key (`REVOKED`) rejection.
  - Encrypted JSON backup export/restore + X25519 key rotation.
  - Backend QR payload validation & rejection of forbidden fields / PID mismatch / malformed JSON.
  - Scannable QR PNG data URL rendering on `PatientHealthCardPage` + `/patients/qr/resolve` contract check.
  - Missing `qr_payload` unavailable state & invalid `qr_payload` `role="alert"` error state.

## 2. Next.js `frontend/` Regression Check
Command: `npx tsc --noEmit; npm run lint`
- **Passed (`exit code 0`, `✔ No ESLint warnings or errors`)**.

## 3. PostgreSQL 18.4 Parity & Crypto Suite (`run_parity.py --vault002`)
Command: `$env:PG_BINDIR = 'D:\Program Files\PostgreSQL\18\bin'; python -u test/run_parity.py --vault002`
- **Passed (`exit code 0`, `98 passed, 4 warnings in 177.66s (0:02:57)`, 0 failed, 0 errors, 0 skipped)**.
- **Isolation Check:** `Public relation/column/ACL snapshot matched before and after VAULT-002.`
