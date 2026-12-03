# MedConnect India — Patient ID Recovery & Identity Protection Architecture

## 1. Self-Service Recovery Workflow
When a patient forgets their permanent Patient Health ID (`MC-P-...`), they can retrieve it using their verified mobile phone number.

```mermaid
sequenceDiagram
    autonumber
    actor Patient
    participant Portal as MedConnect Web / PWA (/patient/recover)
    participant API as FastAPI /api/v1/patients/recover
    participant DB as PostgreSQL
    participant Audit as patient_recovery_events

    Patient->>Portal: Enters registered mobile number
    Portal->>API: POST /patients/otp/request (purpose: "ID_RECOVERY")
    API->>DB: Check if phone blind index exists
    alt Phone Not Found (Anti-Enumeration)
        API-->>Portal: HTTP 200 ("If registered, an OTP has been sent")
    else Phone Found
        API->>API: Dispatch 6-digit OTP
        API-->>Portal: HTTP 200 ("Verification code sent successfully")
    end

    Patient->>Portal: Inputs 6-digit OTP
    Portal->>API: POST /patients/recover (phone, otp)
    API->>API: Verify OTP against HMAC verifier
    alt OTP Valid
        API->>DB: Fetch GlobalPatient by blind index
        API->>Audit: Insert PatientRecoveryEvent(SELF_SERVICE_OTP_RETRIEVAL)
        API-->>Portal: HTTP 200 (permanent_patient_id, full_name, card_status)
        Portal-->>Patient: Displays Permanent ID with 1-click Copy button
    else OTP Invalid / Expired
        API-->>Portal: HTTP 400 (Incorrect / expired code)
    end
```

---

## 2. Anti-Account Enumeration Guarantees
- When a recovery OTP is requested for an unregistered mobile number, the API returns the exact same HTTP 200 success response:
  > *"If this mobile number is registered with MedConnect India, a verification code has been dispatched."*
- An adversary cannot query the recovery endpoint to determine which phone numbers belong to registered patients.

---

## 3. Strict Separation: Identity Recovery vs. Encryption Key Recovery

> [!CAUTION]
> **Fundamental Security Invariant:**
> **Patient ID recovery NEVER unlocks or resets medical report encryption keys.**

In MedConnect India:
1. **Patient Identity Recovery:** Proves ownership of the registered phone number and retrieves the public, alphanumeric Permanent Patient ID (`MC-P-...`).
2. **Account Authentication Recovery:** Resets login credentials (passwords or session tokens).
3. **Cryptographic Key Recovery:** Decryption of stored diagnostic PDFs requires the patient's X25519 private key. Under zero-knowledge architecture, private keys are encrypted client-side using the patient's secret passphrase (PBKDF2-derived master key) and stored in the local vault envelope.
   - Successful OTP verification **does not** decrypt reports.
   - If a patient loses their device, they must either import their encrypted backup file or re-enter their passphrase to reconstruct their private key.

---

## 4. Assisted Support Recovery (Lost Phone Numbers)
If a patient loses access to their physical SIM card or registered mobile number:
- **No Automatic Transfer:** Ownership of a permanent health ID cannot be reassigned merely by claiming ownership over the phone.
- **Assisted Support Workflow:**
  1. Patient presents in-person at an authorized participating laboratory or hospital registration desk.
  2. Patient presents valid government photo identification (Voter ID, Passport, Driving License, or Aadhaar).
  3. Authorized Laboratory Administrator / Registration Officer verifies physical identity and submits an identity change request.
  4. System records dual-authorized audit event in `patient_recovery_events` (`ASSISTED_SUPPORT_CHANGE`).
  5. The patient's mobile number is updated only after supervisor sign-off.
