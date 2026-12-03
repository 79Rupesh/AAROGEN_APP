# MedConnect India — API Endpoint Reference

## Base URLs
- Development: `http://localhost:8000/api/v1`
- Production: `https://api.medconnect.in/api/v1`

---

## Patient Identity & Self-Service Endpoints (`/patients`)

### 1. Request Mobile OTP
`POST /api/v1/patients/otp/request`
- **Description**: Dispatches a 6-digit OTP code to the provided mobile number.
- **Rate Limit**: Maximum 10 requests per 60 seconds per IP address (enforced via `ip_rate_limits`).
- **Request Body**:
  ```json
  {
    "phone_number": "+919876543210",
    "purpose": "REGISTRATION"
  }
  ```
- **Response (200 OK)**:
  ```json
  {
    "success": true,
    "message": "Verification code sent successfully.",
    "resend_after_seconds": 60
  }
  ```

### 2. Register Patient Identity
`POST /api/v1/patients/register`
- **Description**: Verifies submitted OTP and issues a permanent globally unique MedConnect Patient Health ID (`MC-P-...`). If an existing patient with the identical name is already registered to this phone number, returns their existing active card without duplicating identity. If a new name is provided (family member or recycled SIM), creates a separate permanent Patient ID.
- **Request Body**:
  ```json
  {
    "phone_number": "+919876543210",
    "otp_code": "482910",
    "full_name": "Aarav Sharma",
    "birth_year": 1995,
    "email": "aarav@example.com",
    "password": "OptionalPassword123"
  }
  ```
- **Response (201 Created)**:
  ```json
  {
    "permanent_patient_id": "MC-P-44A82-UP6MD-EARXR-X7GA6-WQLLGR-P",
    "full_name": "Aarav Sharma",
    "card_status": "ACTIVE",
    "card_issued_at": "2026-11-24T09:30:00Z",
    "qr_payload": {
      "v": 1,
      "pid": "MC-P-44A82-UP6MD-EARXR-X7GA6-WQLLGR-P"
    }
  }
  ```

### 3. Recover Forgotten Patient ID
`POST /api/v1/patients/recover`
- **Description**: Self-service recovery of permanent Patient ID using mobile OTP and Recycled SIM Demographic Challenge verification.
- **Recycled SIM Policy**:
  - If `legal_name_challenge` is omitted, responds with `requires_challenge: true` and `challenge_type: "LEGAL_NAME"`.
  - If `legal_name_challenge` fails match, logs `SUSPECTED_RECYCLED_SIM_CHALLENGE_FAILED` and blocks recovery.
  - If challenge matches, returns permanent Patient ID and masked name.
- **Request Body**:
  ```json
  {
    "phone_number": "+919876543210",
    "otp_code": "581902",
    "legal_name_challenge": "Aarav Sharma"
  }
  ```
- **Response (200 OK — Success)**:
  ```json
  {
    "found": true,
    "requires_challenge": false,
    "permanent_patient_id": "MC-P-44A82-UP6MD-EARXR-X7GA6-WQLLGR-P",
    "full_name": "A***v S***a",
    "card_status": "ACTIVE",
    "message": "Patient identity resolved successfully. Please record your permanent Patient ID."
  }
  ```

### 4. Resolve Patient QR Code (Staff)
`POST /api/v1/patients/qr/resolve`
- **Description**: Authenticated endpoint for laboratory and medical staff to scan and verify a patient's QR code.
- **Zero-Knowledge Guarantee**: Returns identity and card validity ONLY. Diagnostic medical reports are NEVER returned without separate explicit patient consent.
- **Request Body**:
  ```json
  {
    "pid": "MC-P-44A82-UP6MD-EARXR-X7GA6-WQLLGR-P"
  }
  ```
- **Response (200 OK)**:
  ```json
  {
    "valid": true,
    "permanent_patient_id": "MC-P-44A82-UP6MD-EARXR-X7GA6-WQLLGR-P",
    "patient_name": "Aarav Sharma",
    "card_status": "ACTIVE",
    "consent_required": true,
    "message": "Patient identity confirmed. Explicit patient consent is required to access diagnostic test history."
  }
  ```

---

## Authentication Endpoints (`/auth`)

- `POST /api/v1/auth/register`: Register healthcare staff user.
- `POST /api/v1/auth/login`: Authenticate staff user; returns access token and refresh token.
- `POST /api/v1/auth/refresh`: Refresh JWT tokens with automatic reuse detection.
- `POST /api/v1/auth/logout`: Revoke active session tokens.

---

## Clinical LIS & Diagnostic Endpoints (`/clinical`)

- `POST /api/v1/clinical/orders`: Create laboratory test order.
- `POST /api/v1/clinical/orders/{id}/results`: Post validated analyzer test results.
- `POST /api/v1/clinical/reports/generate`: Generate digitally certified (Ed25519) and encrypted (AES-256-GCM) clinical report PDF.
