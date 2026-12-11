# AAROGEN — WEB-002 Keystore Implementation

## 1. Module Architecture (`frontend-vite/src/lib/crypto/keystore.ts`)
- **Format Compatibility:** Matches `frontend/src/lib/keystore.ts` `EncryptedVaultEnvelope` (`version: "1.0"`, `kdf: "PBKDF2-HMAC-SHA256"`, `iterations: 600000`, 16-byte `salt`, 12-byte `iv`, 48-byte+ AES-GCM `ciphertext`, 32-byte Base64 X25519 `publicKey`).
- **Key Generation & Derivation:** Uses `generateX25519KeyPair()` and `publicKeyForVault()` from `reportCrypto.ts`.
- **Lifecycle Controls:**
  - `createPatientVault(passphrase)`: Generates X25519 keypair, derives 256-bit AES-GCM wrapping key via PBKDF2, stores only encrypted envelope in `localStorage` under `medconnect_patient_vault_envelope:<userId>`.
  - `unlockPatientVault(passphrase, envelope, options)`: Decrypts in volatile memory, verifies `publicKeyForVault(privateKey)` matches `envelope.publicKey` (and optional `expectedPublicKey`), rejects `keyStatus === "REVOKED"`.
  - `lockVault()`: Scrubs `activeInMemoryPrivateKey.fill(0)` and clears active buffers; automatically invoked on `logout()` and account change in `AuthContext.tsx`.
  - `stagePatientVault` / `confirmPatientVault`: Supports safe X25519 key rotation with `PUT /api/v1/patients/me/public-key`.
  - `exportVaultJson` / `importVaultJson`: Encrypted `.json` backup export & validated restore (`100,000 <= iterations <= 2,000,000`).

## 2. UI Integration
- **`PatientProfilePage.tsx`:** Dedicated **Encryption Keystore & Recovery** card with lock/unlock, create/rotate keypair, encrypted `.json` backup/restore, and explicit notice that 14-digit Health ID OTP recovery does not recover private encryption keys.
- **`EncryptedReportViewerModal.tsx`:** Automatically uses `getActivePrivateKey()` when unlocked, offers inline passphrase unlock when an encrypted local envelope exists, and preserves raw key entry fallback.
