# MedConnect India — Digital Patient Card & Secure QR Code Architecture

## 1. Digital Patient Card Specification
The **Digital MedConnect Patient Card** is an interoperable, portable health card accessible from smartphones, tablets, laptops, and desktop browsers.

```
┌──────────────────────────────────────────────────────────────────┐
│  + MedConnect India                 [ ACTIVE / VERIFIED ]        │
│    National Digital Health Identity Card                         │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  PATIENT NAME                       ┌─────────────────────────┐  │
│  Rahul Kumar Sharma                 │  █████████████████████  │  │
│                                     │  ██ ▄▄▄▄▄ █▀ █ ▄▄▄▄▄ ██  │  │
│  PERMANENT PATIENT ID               │  ██ █   █ █  █ █   █ ██  │  │
│  [ MC-P-7K9AB-3D2EF-8X4GH-Q ] [📋]   │  ██ █▄▄▄█ █▀▀█ █▄▄▄█ ██  │  │
│                                     │  █████████████████████  │  │
│  ISSUED DATE     NETWORK            │  ██  ▀ █▄▀▀▄█ ▀ ▄█ ▄  ██  │  │
│  24 Nov 2026     All Partner Labs   │  █████████████████████  │  │
│                                     └─────────────────────────┘  │
│                                      Scan for Clinical Intake    │
├──────────────────────────────────────────────────────────────────┤
│  Notice: Identifies patient identity only. Explicit patient      │
│  consent required to access medical diagnoses or test history.   │
└──────────────────────────────────────────────────────────────────┘
```

---

## 2. Secure QR Code Payload & Resolution Rules

### Payload Schema
The QR payload is versioned, opaque, and strictly minimized:

```json
{
  "v": 1,
  "type": "MEDCONNECT_PATIENT_CARD",
  "pid": "MC-P-7K9AB-3D2EF-8X4GH-1J5KL-9M2NPQ-R",
  "issuer": "MedConnect India National Network"
}
```

### Strict Non-Disclosure Rules:
- **No Demographics or Legal Names:** The QR payload contains **NO** patient name, phone number, gender, age, or address, preventing visual or offline eavesdropping.
- **No Medical Data:** The QR code **NEVER** contains clinical diagnoses, test results, prescription history, or report PDFs.
- **No Private Keys or Session Tokens:** The QR code contains no cryptographic private keys or reusable authorization tokens.

---

## 3. Clinical Intake & Doctor Scan Workflow

```mermaid
sequenceDiagram
    autonumber
    actor Patient
    actor Doctor
    participant Scanner as MedConnect Scanner App / Camera
    participant API as FastAPI /api/v1/patients/qr/resolve
    participant DB as PostgreSQL

    Patient->>Doctor: Displays Digital Card QR on mobile screen
    Doctor->>Scanner: Scans QR payload
    Scanner->>API: POST /patients/qr/resolve {"pid": "MC-P-..."} (with Doctor JWT)
    API->>API: Validate PID format and mod-32 checksum
    API->>DB: Query GlobalPatient record by permanent_patient_id
    alt Patient Exists
        API-->>Scanner: HTTP 200 {"valid": true, "name": "...", "consent_required": true}
        Note over Scanner,Doctor: Doctor sees verified identity, but NO diagnostic records
        Doctor->>API: Request Clinical Consent (OTP / In-App approval)
    else Patient Not Found
        API-->>Scanner: HTTP 404 ("Patient identity not registered")
    end
```

### Security Guarantees:
1. Scanning a patient's QR code confirms patient identity and accessioning routing.
2. It **does NOT bypass consent** or grant immediate unauthenticated viewing of patient test history.
3. Access to historical reports requires an active record in `consent_grants`.
