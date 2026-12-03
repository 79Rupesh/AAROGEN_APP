# MedConnect India — Phase 4 Cryptographic Compatibility Specification
**Standardized Zero-Knowledge End-to-End Encryption Envelope**

---

## 1. Executive Summary & Objective

In **Phase 4** of MedConnect India, patient diagnostic reports and clinical laboratory records are secured using a Zero-Knowledge hybrid encryption architecture. Medical PDF documents are encrypted on the server before storage and can only be decrypted inside the patient's web browser using their personal cryptographic private key.

Under this architecture:
- The MedConnect India backend, database administrators, cloud storage providers, and network intermediaries **never hold or receive the patient's private key**.
- The server stores only ciphertext payloads and recipient key capsules.
- Decryption occurs strictly client-side inside the browser sandbox, rendering the decrypted PDF in volatile browser memory without writing unencrypted clinical data to local disk or server logs.

This specification documents the exact byte formats, encodings, key agreement parameters, and cryptographic algorithms required to achieve 100% cross-language compatibility between the Python backend (`cryptography` hazmat library) and the Next.js TypeScript frontend (Web Crypto API + `@noble/curves`).

---

## 2. Cryptographic Primitive Mapping

| Operation | Backend Implementation (`app.core.crypto`) | Frontend Client Implementation (`src/lib/crypto.ts`) | Wire / Storage Format |
| :--- | :--- | :--- | :--- |
| **Symmetric Bulk Encryption** | AES-256-GCM (`AESGCM` Hazmat) | Web Crypto `crypto.subtle.decrypt({ name: "AES-GCM" })` | RFC 4648 Base64 string of `ciphertext \|\| 16-byte tag` |
| **Nonce / IV Generation** | 96-bit (12 bytes) CSPRNG (`os.urandom(12)`) | 96-bit (12 bytes) Uint8Array | RFC 4648 Base64 string (16 characters) |
| **Authentication Tag** | 128-bit (16 bytes) GCM Tag | Appended to ciphertext (standard Web Crypto format) | 16-byte binary at end of ciphertext |
| **Associated Data (AAD)** | `None` / Empty | `undefined` / Empty Uint8Array | Not transmitted |
| **Key Agreement (KEM)** | X25519 (`cryptography.hazmat.primitives.asymmetric.x25519`) | `@noble/curves/x25519` (`x25519.getSharedSecret`) | Raw 32 bytes, Base64 encoded |
| **Key Derivation (KDF)** | HKDF-SHA256 (`HKDF` with `hashes.SHA256`) | `@noble/hashes/hkdf` (`hkdf` with `sha256`) | 32-byte derived Key Encryption Key (KEK) |
| **HKDF Salt** | `None` (RFC 5869 maps null salt to 32 bytes of zeros `0x00`) | 32 bytes of zeros (`new Uint8Array(32)`) or null | 32 bytes zeros |
| **HKDF Info String** | `b"medconnect-dek-encapsulation"` | `new TextEncoder().encode("medconnect-dek-encapsulation")` | ASCII string literal |
| **Digital Certification** | Ed25519 (`cryptography.hazmat.primitives.asymmetric.ed25519`) | `@noble/curves/ed25519` (`ed25519.verify`) | 64-byte signature, Base64/Hex encoded |

---

## 3. Data Encryption Key (DEK) Encapsulation Format

Each encrypted diagnostic report has a unique, cryptographically random 256-bit (32-byte) symmetric Data Encryption Key (DEK).

To deliver this DEK to the patient without exposing it:
1. The backend generates an ephemeral X25519 keypair: `(ephemeral_priv, ephemeral_pub)`.
2. The backend computes the shared secret:
   $$\text{shared\_secret} = \text{X25519}(\text{ephemeral\_priv}, \text{patient\_pub})$$
3. A 256-bit Key Encryption Key (KEK) is derived via HKDF-SHA256:
   $$\text{KEK} = \text{HKDF-SHA256}(\text{IKM}=\text{shared\_secret}, \text{salt}=0^{32}, \text{info}=\text{"medconnect-dek-encapsulation"}, \text{length}=32)$$
4. The 32-byte DEK is encrypted with AES-256-GCM using `KEK` and a random 96-bit nonce.
5. The resulting capsule dictionary is stored and transmitted to the client:
   ```json
   {
     "ephemeral_public_key": "<Base64 encoded 32-byte raw public key>",
     "encrypted_dek": "<Base64 encoded (32-byte DEK ciphertext + 16-byte tag)>",
     "nonce": "<Base64 encoded 12-byte IV>"
   }
   ```

---

## 4. Client-Side Decapsulation & Decryption Algorithm

When the patient views their report in the Next.js frontend:

1. **Patient Key Retrieval:**
   - The patient's 32-byte X25519 private key is retrieved from the local browser vault (unlocked with the patient's passphrase via PBKDF2).
2. **Key Agreement:**
   - The browser decodes `ephemeral_public_key` from Base64 to `Uint8Array(32)`.
   - The browser computes the identical shared secret using `@noble/curves/x25519`:
     $$\text{shared\_secret} = \text{x25519.getSharedSecret}(\text{patient\_priv}, \text{ephemeral\_pub})$$
3. **Key Derivation:**
   - The browser computes `KEK` using `@noble/hashes/hkdf`:
     $$\text{KEK} = \text{hkdf}(\text{sha256}, \text{shared\_secret}, \text{salt}=\text{new Uint8Array(32)}, \text{info}=\text{TextEncoder("medconnect-dek-encapsulation")}, \text{length}=32)$$
4. **Unwrap DEK:**
   - The browser imports `KEK` into Web Crypto: `crypto.subtle.importKey("raw", kekBytes, { name: "AES-GCM" }, false, ["decrypt"])`.
   - The browser decrypts `encrypted_dek` with `nonce` to obtain the plaintext 32-byte `DEK`.
5. **Decrypt Report Payload:**
   - The browser imports the recovered `DEK`: `crypto.subtle.importKey("raw", dekBytes, { name: "AES-GCM" }, false, ["decrypt"])`.
   - The browser decodes the document `ciphertext` and `nonce`.
   - `crypto.subtle.decrypt({ name: "AES-GCM", iv: nonce }, dekKey, ciphertextBytes)` yields the raw PDF bytes.
6. **In-Memory Display & Zero-Trace Hygiene:**
   - The raw PDF `ArrayBuffer` is converted to a volatile `Blob` (`application/pdf`) and bound to an Object URL (`URL.createObjectURL(blob)`).
   - Sensitive byte arrays in memory (`dekBytes`, `kekBytes`, `sharedSecret`) are explicitly zeroed out (`array.fill(0)`).
   - When the viewer modal closes or the patient navigates away, `URL.revokeObjectURL(blobUrl)` is immediately triggered.

---

## 5. Web Crypto API Considerations

- **Why `@noble/curves` for X25519?**
  While W3C Web Cryptography API includes proposals for Curve25519 (`NODE-ED25519` / `X25519`), browser vendor support is fragmented (Firefox and Safari lack standard `SubtleCrypto.deriveBits` support for X25519). `@noble/curves` is an audited, zero-dependency, constant-time pure TypeScript implementation that works uniformly across all modern browsers and Node.js.
- **Why Native Web Crypto for AES-GCM?**
  Standard Web Crypto `SubtleCrypto.decrypt({ name: "AES-GCM" })` is universally implemented in all evergreen browsers and executes via hardware AES-NI instructions, ensuring maximum throughput and side-channel resistance for large clinical PDF payloads.

---

## 6. Compatibility Verification Matrix

| Verification Vector | Expected Result | Fail Mode Action |
| :--- | :--- | :--- |
| Valid patient private key matching capsule | Decryption succeeds; valid PDF header `%PDF-1.4` | Render document viewer |
| Wrong patient private key | Decapsulation throws AES-GCM authentication tag mismatch (`OperationError`) | Reject with `"Invalid key or unauthorized recipient"` |
| Tampered ciphertext byte | Web Crypto throws `OperationError` | Reject with `"Integrity violation: Report ciphertext corrupted"` |
| Tampered nonce byte | Web Crypto throws `OperationError` | Reject with `"Integrity violation: Nonce mismatch"` |
| Cross-tenant or cross-patient attempt | Backend returns HTTP 403 / 404 before ciphertext transmission | Access Denied |
