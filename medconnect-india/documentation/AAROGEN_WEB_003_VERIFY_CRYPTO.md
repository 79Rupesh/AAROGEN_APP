# AAROGEN — WEB-003-VERIFY Cryptography & Keystore

- **Doctor Vault (`frontend-vite/src/lib/crypto/keystore.ts`):** Uses `PBKDF2-HMAC-SHA256` (`600,000` iterations) + `AES-256-GCM` wrapping 32-byte X25519 private keys in `localStorage` (`medconnect_doctor_vault_envelope:<userId>`). Plaintext private keys are never persisted or transmitted.
- **Proof-of-Possession (`computeDoctorKeyPopMac`):** Verified byte-compatible with `backend/app/core/crypto.py` (`HKDF-SHA256`, salt=`challenge_nonce`, info=`"medconnect-doctor-key-pop"`, `HMAC-SHA256` over `enroll:<userId>:<pubB64>:<nonceB64>`).
- **Report Decryption (`DoctorEncryptedReportModal.tsx`):** Fetches `/doctors/reports/{id}/capsule`, rejects `REVOKED` doctor/signer keys, verifies Ed25519 signature, decrypts X25519 + HKDF-SHA256 + AES-256-GCM bundle, verifies SHA-256 PDF digest, zeroes private key buffers in `finally`, and revokes `URL.createObjectURL` on unmount.
