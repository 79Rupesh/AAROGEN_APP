# MedConnect India — Browser-Side Patient PDF Decryption
**End-to-End Cryptographic Protocol, Data Flow & In-Memory Hygiene**

---

## 1. Architectural Overview & Workflow

The MedConnect India Browser-Side Patient PDF Decryption subsystem enables authenticated patients to decrypt and review certified diagnostic laboratory reports inside their web browser without exposing unencrypted documents to the network or server.

```
┌────────────────────────────────┐                 ┌────────────────────────────────┐
│       FASTAPI BACKEND          │                 │     NEXT.JS WEB BROWSER        │
└──────────────┬─────────────────┘                 └──────────────┬─────────────────┘
               │                                                  │
               │  1. GET /api/v1/patients/reports/{id}/encrypted  │
               │◄─────────────────────────────────────────────────┤
               │                                                  │
               │  2. Verify Patient Ownership or Consent Grant    │
               │  3. Return Ciphertext Bundle + Key Capsule       │
               │─────────────────────────────────────────────────►│
               │                                                  │
               │                                                  │ 4. Retrieve Patient X25519 Private Key
               │                                                  │ 5. Compute Shared Secret (ECDH)
               │                                                  │ 6. Derive KEK via HKDF-SHA256
               │                                                  │ 7. Decapsulate DEK via AES-256-GCM
               │                                                  │ 8. Decrypt PDF Payload via AES-256-GCM
               │                                                  │ 9. Verify Ed25519 Pathologist Signature
               │                                                  │ 10. Render volatile in-memory Blob URL
               │                                                  │ 11. Scrub keys & revoke URL on close
```

---

## 2. Server-Side Diagnostic Report Packaging

When a pathologist verifies and certifies a laboratory report (`ClinicalReportGenerator.generate_and_encrypt`):
1. **Digital Certification:** The pathologist signs report metadata with their Ed25519 private key:
   $$\text{sig} = \text{Ed25519.sign}(\text{"report\_num:mrn:title:date"}, K_{\text{pathologist\_priv}})$$
2. **PDF Compilation:** ReportLab renders an official ISO 15189 / NABL compliant diagnostic document incorporating the signature and laboratory accreditation details.
3. **Symmetric Document Encryption:**
   - A random 256-bit Document Encryption Key (DEK) is generated (`AESGCM.generate_key(256)`).
   - The PDF bytes are encrypted with AES-256-GCM using a random 96-bit nonce.
4. **Key Encapsulation Mechanism (KEM):**
   - An ephemeral X25519 keypair is generated: $(K_{\text{eph\_priv}}, K_{\text{eph\_pub}})$.
   - The ECDH shared secret with the patient's registered public key is calculated:
     $$\text{shared\_secret} = \text{X25519}(K_{\text{eph\_priv}}, K_{\text{patient\_pub}})$$
   - A 256-bit Key Encryption Key (KEK) is derived via HKDF-SHA256 with `info=b"medconnect-dek-encapsulation"`.
   - The DEK is encrypted with AES-256-GCM using `KEK`.
   - The capsule $\{ \text{encrypted\_dek}, \text{nonce}, \text{ephemeral\_public\_key} \}$ is stored in `report_key_capsules`.

---

## 3. Client-Side Decapsulation & Decryption Protocol

Inside `frontend/src/lib/crypto.ts`:

### Step 1: Recover DEK (`unwrapReportKey`)
```ts
const ephemeralPubKey = base64ToUint8Array(capsule.ephemeral_public_key);
const encryptedDek = base64ToUint8Array(capsule.encrypted_dek);
const nonce = base64ToUint8Array(capsule.nonce);

// 1. Compute ECDH shared secret using @noble/curves/x25519
const sharedSecret = x25519.getSharedSecret(patientPrivateKey, ephemeralPubKey);

// 2. Derive KEK via HKDF-SHA256
const salt = new Uint8Array(32); // RFC 5869 null salt maps to HashLen zeros
const info = new TextEncoder().encode("medconnect-dek-encapsulation");
const kek = hkdf(sha256, sharedSecret, salt, info, 32);

// 3. Decrypt DEK using Web Crypto AES-256-GCM
const cryptoKey = await window.crypto.subtle.importKey("raw", kek, { name: "AES-GCM" }, false, ["decrypt"]);
const rawDekBuffer = await window.crypto.subtle.decrypt({ name: "AES-GCM", iv: nonce, tagLength: 128 }, cryptoKey, encryptedDek);

// 4. Memory Scrubbing: immediately overwrite shared secret and KEK
sharedSecret.fill(0);
kek.fill(0);
```

### Step 2: Decrypt PDF Payload (`decryptReportPdf`)
```ts
const ciphertextBytes = base64ToUint8Array(ciphertextB64);
const nonceBytes = base64ToUint8Array(nonceB64);

const docCryptoKey = await window.crypto.subtle.importKey("raw", dek, { name: "AES-GCM" }, false, ["decrypt"]);
const plaintextBuffer = await window.crypto.subtle.decrypt(
  { name: "AES-GCM", iv: nonceBytes, tagLength: 128 },
  docCryptoKey,
  ciphertextBytes
);

// Zero out DEK
dek.fill(0);

// Return volatile Blob
return new Blob([plaintextBuffer], { type: "application/pdf" });
```

---

## 4. In-Memory Display & Zero-Trace Hygiene

1. **Blob URL Binding:** The decrypted PDF `Blob` is mapped to an ephemeral Object URL via `URL.createObjectURL(pdfBlob)`.
2. **Iframe Isolation:** The PDF is displayed within an in-memory `<iframe>` inside the viewer modal.
3. **Immediate Revocation:**
   - When the patient closes the modal, `URL.revokeObjectURL(blobUrl)` is immediately executed.
   - On component unmount (`useEffect` cleanup), any active Blob URL is revoked.
   - When the user locks their vault or logs out, all decrypted state is wiped.
4. **No Local Persistence:** Decrypted clinical plaintext is never written to `localStorage`, `sessionStorage`, or browser IndexedDB cache.
