# MedConnect India — Patient Key Management Architecture
**Zero-Knowledge Client-Side Key Lifecycle & Sovereign Vault Specification**

---

## 1. Threat Model & Architectural Principles

MedConnect India enforces a strict **Zero-Knowledge Architecture** for patient clinical records. In traditional healthcare systems, patient encryption keys are frequently held in server-side key management services (KMS) or database columns, leaving medical data vulnerable to server compromise, insider threats, and administrative overreach.

### Core Principles
1. **Zero Server Private Keys:** The central backend, database administrators, and cloud providers never generate, store, transmit, or process patient private decryption keys.
2. **Sovereign Derivation:** The patient's cryptographic identity is rooted in a user-controlled passphrase, derived via high-iteration password-based key derivation (PBKDF2-HMAC-SHA256).
3. **No Escrow / No Backdoors:** There are no administrative recovery keys or master escrow overrides. If a patient loses their passphrase and backup envelope, data cannot be recovered by MedConnect India operators.
4. **Volatile Memory Hygiene:** Unwrapped private keys and derived Key Encryption Keys (KEKs) reside solely in ephemeral JavaScript memory during an active, unlocked browser session and are actively scrubbed upon lock or logout.

---

## 2. Cryptographic Vault Lifecycle

```
[User Passphrase] 
       │
       ▼ (PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte random salt)
 [Master KEK] (AES-256-GCM)
       │
       ├──► Encrypts [X25519 Private Key (32 bytes)] ──► Stored as Encrypted Vault Envelope (Local Storage / JSON Backup)
       │
       └──► [X25519 Public Key (32 bytes)] ───────────► Registered on Server (Global Patient Registry)
```

### A. Vault Creation (`createPatientVault`)
1. User provides a passphrase ($\ge 8$ characters).
2. Browser CSPRNG (`window.crypto.getRandomValues`) generates:
   - 16-byte cryptographic salt.
   - 12-byte initialization vector (IV / Nonce).
   - 32-byte X25519 private key.
3. The corresponding 32-byte X25519 public key is computed via Curve25519 base point multiplication (`x25519.getPublicKey`).
4. Master KEK is derived via Web Crypto API:
   $$\text{Master KEK} = \text{PBKDF2-SHA256}(\text{Passphrase}, \text{Salt}, \text{Iterations}=600{,}000, \text{Len}=256\text{ bits})$$
5. The 32-byte private key is encrypted with AES-256-GCM using `Master KEK` and `IV`.
6. An `EncryptedVaultEnvelope` is generated and saved to browser storage:
   ```json
   {
     "version": "1.0",
     "kdf": "PBKDF2-HMAC-SHA256",
     "iterations": 600000,
     "salt": "<Base64 16 bytes>",
     "iv": "<Base64 12 bytes>",
     "ciphertext": "<Base64 48 bytes (32-byte key + 16-byte GCM tag)>",
     "publicKey": "<Base64 32 bytes>",
     "created_at": "2026-11-23T12:00:00.000Z"
   }
   ```
7. The public key is registered with the backend via `PUT /api/v1/patients/me/public-key`.

### B. Vault Unlock (`unlockPatientVault`)
1. User enters passphrase in the UI unlock modal.
2. Browser re-derives `Master KEK` using the stored salt and iteration count.
3. AES-256-GCM decryption is performed on `ciphertext`.
   - **Success:** Private key is loaded into active memory (`activeInMemoryPrivateKey`).
   - **Failure:** Web Crypto throws an `OperationError` (authentication tag mismatch). The UI alerts the user that the passphrase was incorrect or the vault was tampered with.

### C. Active Memory Scrubbing (`lockVault`)
When the user locks the vault, navigates away, or logs out:
1. The memory buffer holding the raw private key is overwritten with zeros:
   ```ts
   if (activeInMemoryPrivateKey) {
     activeInMemoryPrivateKey.fill(0);
     activeInMemoryPrivateKey = null;
   }
   ```
2. Any active PDF Object URLs created with `URL.createObjectURL` are revoked with `URL.revokeObjectURL(blobUrl)`.

---

## 3. Key Backup, Export & Recovery

### Client-Side Armored Backup
- Patients can export their encrypted vault envelope at any time by clicking "Backup Vault".
- The backup is downloaded as a standardized JSON file (`medconnect-vault-backup-YYYY-MM-DD.json`).
- Because the private key within the backup is protected by 600,000 rounds of PBKDF2 and AES-256-GCM, the backup file itself is safe against offline extraction without the passphrase.

### Cross-Device Portability
- To access records on a new device (e.g., smartphone or alternate laptop), the patient selects "Import Existing Backup" on the new device and enters their passphrase.
- No interaction with platform administrators or central key recovery services is required.

---

## 4. Usability vs. Security Trade-Off Analysis

| Dimension | MedConnect Zero-Knowledge Design | Traditional Centralized Healthcare | Trade-Off Rationale |
| :--- | :--- | :--- | :--- |
| **Data Breach Resistance** | **Absolute.** Compromise of cloud database yields only indecipherable ciphertexts and capsules. | **Low.** Compromised servers expose plaintext records. | In healthcare, catastrophic leak of diagnostic records is unacceptable. |
| **Insider Threat Defense** | Database administrators and central support staff cannot access clinical data. | System administrators frequently have unrestricted DB access. | Eliminates rogue staff or administrative coercion risks. |
| **Lost-Passphrase Recovery** | Data is permanently unrecoverable without passphrase and backup file. | Administrator can reset password and regain access. | Escrow backdoors inherently create targets for nation-state and criminal threat actors. Clear warnings are displayed to users. |
| **Hardware Requirements** | Zero specialized hardware. Operates via Web Crypto API in all evergreen browsers. | Requires server HSMs (Hardware Security Modules). | Enables universal accessibility across rural and urban Indian health centers. |
