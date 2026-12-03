# MedConnect India — Mobile OTP Verification & Security Architecture

## 1. Zero-Plaintext Verifier Architecture
Plaintext OTP codes are **never stored in the database and never logged** in application or server logs. 

Instead, MedConnect India stores an HMAC-SHA256 verifier hash computed with a server-side pepper:
$$\text{verifier\_hash} = \text{HMAC-SHA256}(\text{settings.OTP\_PEPPER}, \text{phone} \mathbin{\Vert} \text{otp} \mathbin{\Vert} \text{purpose})$$

Even in the event of an unauthorized database read, an attacker cannot derive valid OTP codes.

```mermaid
sequenceDiagram
    autonumber
    actor Patient
    participant API as FastAPI /api/v1/patients/otp
    participant DB as PostgreSQL (otp_verifications)
    participant Provider as SMS Provider (Twilio/Mock)

    Patient->>API: POST /otp/request (phone, purpose)
    API->>API: Normalize to E.164 (+91XXXXXXXXXX)
    API->>DB: Check active unexpired OTP for cooldown
    alt Cooldown Active (< 60s)
        API-->>Patient: HTTP 429 (Wait remaining seconds)
    else Cooldown Cleared
        API->>API: Generate 6-digit random code via secrets.randbelow
        API->>API: Compute HMAC-SHA256 verifier hash
        API->>DB: Invalidate old unverified OTPs & Insert new record
        API->>Provider: send_otp(phone, otp_code, purpose)
        API-->>Patient: HTTP 200 ("Verification code sent successfully")
    end

    Patient->>API: POST /otp/verify (phone, otp_code, purpose)
    API->>DB: Fetch active record by phone_blind_index & purpose
    API->>API: Compare HMAC(submitted_code) with stored verifier
    alt Code Matches & Attempts < 5
        API->>DB: Mark is_verified = True, verified_at = now
        API-->>Patient: HTTP 200 ("Mobile number verified successfully")
    else Code Mismatch
        API->>DB: Increment attempts count atomically
        API-->>Patient: HTTP 400 (Incorrect code, X attempts remaining)
    end
```

---

## 2. Security Parameters & Controls

| Security Parameter | Enforced Value | Description & Purpose |
| :--- | :--- | :--- |
| **Code Length** | 6 Digits (Numeric) | $1,000,000$ possible combinations generated via CSPRNG `secrets.randbelow`. |
| **Expiry Lifetime** | 300 Seconds (5 Mins) | Unused codes expire automatically at database and API layers. |
| **Resend Cooldown** | 60 Seconds | Throttles rapid repeated dispatch requests to prevent SMS bombing and budget exhaustion. |
| **Maximum Attempts** | 5 Attempts | Locks out and invalidates the active OTP record upon 5 failed verification attempts. |
| **Atomic Invalidation**| Single-Use | Generating a new OTP marks all prior unverified OTPs for that phone and purpose as expired. |
| **Multi-Worker Safety**| Database-Backed | `otp_verifications` table in PostgreSQL ensures consistent state across multi-node clusters. |

---

## 3. Provider Independence & Production Enforcement

1. **Provider Abstraction (`BaseSMSProvider`):**
   - The application defines an abstract interface `send_otp(phone_number, otp_code, purpose)`.
   - Production deployments connect to Twilio, Gupshup, or Meta WhatsApp Cloud API via standard configuration keys in `.env`.
2. **Production Enforcement Guard:**
   - In `MockSMSProvider`, if `settings.ENVIRONMENT == "production"`, a fatal `RuntimeError` is raised immediately:
     ```python
     if settings.ENVIRONMENT == "production":
         raise RuntimeError("CRITICAL SECURITY ALERT: MockSMSProvider is strictly prohibited in production mode.")
     ```
   - No mock bypass, fixed OTP, or backdoor exists in the production code path.
