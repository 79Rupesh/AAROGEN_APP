# MedConnect India — Security, Privacy & Cryptographic Engineering Requirements

## 1. Threat Model & Security Realism
In accordance with professional application security engineering standards:
> [!CAUTION]
> **Security Engineering Realism Principle:** No digital system is mathematically or practically "unhackable." Client-side JavaScript running in web browsers cannot guarantee absolute in-memory RAM erasure due to V8 garbage collection behavior. Security in MedConnect India is built upon defense-in-depth, cryptographic boundaries, strict tenant isolation, least privilege, and auditable accountability.

### Major Threat Vectors Evaluated:
1. **Cross-Tenant Intrusion (IDOR / RLS Bypass):** A malicious laboratory attempts to query or tamper with patient orders belonging to another independent laboratory tenant.
2. **Platform Operator Eavesdropping:** Platform cloud administrators attempting to read patient medical records from central database tables.
3. **Cross-Site Scripting (XSS) & Token Theft:** Malicious injected JavaScript attempting to steal patient private keys from memory or access tokens from web storage.
4. **Brute-Force & Identity Enumeration:** Attackers enumerating mobile numbers or guessing patient IDs to discover medical diagnosis history.
5. **Unauthorized Printing Partner Exploitation:** A cyber cafe operator attempting to print multiple copies or harvest patient reports.

---

## 2. Cryptographic Architecture & Envelope Specification

```
                               ┌──────────────────────────────────────────────────────────┐
                               │             PATIENT DIAGNOSTIC REPORT ENVELOPE           │
                               ├──────────────────────────────────────────────────────────┤
                               │ 1. Ephemeral X25519 Public Key (32 bytes raw)           │
                               │ 2. Encrypted Data Encryption Key (AES Key Wrap - 40 B)   │
                               │ 3. Initialization Vector / Nonce (96-bit AES-GCM)        │
                               │ 4. Ciphertext (AES-256-GCM Encrypted PDF Payload)        │
                               │ 5. GCM Authentication Tag (128-bit integrity tag)        │
                               │ 6. Associated Authenticated Data (AAD: LabID+ReportID)   │
                               │ 7. Ed25519 Digital Signature of Pathologist (64 bytes)   │
                               └──────────────────────────────────────────────────────────┘
```

### Protocol Parameters:
- **Asymmetric Key Agreement:** X25519 (Curve25519 ECDH via Web Crypto / `@noble/curves`).
- **Key Derivation Function:** HKDF-SHA256 (RFC 5869) with high-entropy salt and domain info string: `MedConnect-Report-Wrapping-v1`.
- **Symmetric Cipher:** AES-256-GCM (NIST SP 800-38D) with unique 12-byte nonces generated via cryptographically secure pseudo-random number generator (`crypto.getRandomValues`).
- **Digital Signatures:** Ed25519 (PureEdDSA) verifying that the report was verified by a certified pathologist holding a registered cryptographic key pair.
- **Passphrase Key Stretching:** PBKDF2 with HMAC-SHA256, 100,000 iterations minimum, and 16-byte random salt.

---

## 3. Patient Identity & Consent Architecture (Non-Aadhaar Dependent)

1. **Privacy-Preserving Global Patient Identifier (MC-PID):**
   - Format: `MC-P-[YEAR]-[RANDOM_ALPHANUMERIC_CHECKSUM]` (e.g. `MC-P-2026-8K4F92`).
   - Generated using secure random generation with a Luhn-mod-36 check digit.
   - Does NOT encode personal demographic data (no Aadhaar, DOB, or PII embedded in ID string).
2. **Blinded Index Patient Matching:**
   - When a patient visits a new participating laboratory, the patient provides their mobile number.
   - The system calculates an HMAC-SHA256 blinded hash using a server-side secret Pepper: `HMAC_SHA256(Pepper, NormalizedMobile)`.
   - Laboratories query the blinded index to discover existing health identities without exposing unencrypted mobile directories.
3. **Lost Patient ID Recovery Protocol:**
   - If a patient loses their physical or digital card, recovery is initiated via:
     1. Providing the registered mobile number.
     2. Delivering a 6-digit Time-Based One-Time Password (TOTP) via SMS / WhatsApp.
     3. Secondary verification (matching patient Year of Birth or Mother's Maiden initial).
     4. Upon successful verification, the Permanent Health ID is resent to the patient's verified channel.

---

## 4. Emergency Break-Glass Architecture
For genuine, life-threatening clinical emergencies (e.g., unconscious trauma patient in an emergency room):
- **Eligible Roles:** Verified Emergency Physicians holding active NMC credentials.
- **Reason Capture:** Physician must enter mandatory clinical emergency reason and hospital facility ID.
- **Dual-Verification / Notification:** System logs emergency access and immediately dispatches a high-priority SMS/WhatsApp alert to the patient and their emergency contact.
- **Audit Trail & Post-Access Review:** Every break-glass event is flagged for mandatory compliance audit within 24 hours to prevent abuse.
- **Cryptographic Reality:** If strict end-to-end zero-knowledge encryption is enforced, the emergency clinician can only access data if the emergency room possesses a pre-authorized hospital institutional key or an emergency key capsule was provisioned during patient onboarding.

---

## 5. Security & Privacy Hardening Rules

1. **Content Security Policy (CSP):**
   - Restrict script execution to trusted origins (`'self'`).
   - Disallow `unsafe-eval` and `unsafe-inline` scripts to protect the Web Crypto in-memory vault against XSS attacks.
2. **PostgreSQL RLS Non-Bypassability:**
   - All runtime application queries must run as `medconnect_app_user` with `NOBYPASSRLS` and `NOSUPERUSER`.
   - Database migrations must run via a separate privileged role (`medconnect_admin`) and never through the web application connection pool.
3. **Ephemeral Print Tokens:**
   - Print tokens must be single-use, cryptographically random (128-bit entropy), bound to the specific printing partner, and automatically invalidated within 15 minutes of generation or upon completion of 1 print spool.
4. **Indian DPDP Act 2023 Alignment:**
   - Purpose limitation, storage limitation, right to grievance redressal, and right to withdraw consent are natively enforced in the `consent_grants` data model.
