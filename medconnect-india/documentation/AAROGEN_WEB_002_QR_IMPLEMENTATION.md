# AAROGEN — WEB-002 Digital Health Card QR Implementation

## 1. Backend Contract (`backend/app/services/patient_id_service.py` & `patients.py`)
- `GET /api/v1/patients/card` returns `PatientCardResponse` with `qr_payload = { v: 1, type: "MEDCONNECT_PATIENT_CARD", pid: clean_id, issuer: "MedConnect India National Network" }`.
- `POST /api/v1/patients/qr/resolve` is restricted to authorized medical/laboratory staff, validates the `pid` checksum, logs `STAFF_QR_SCAN_RESOLUTION`, and returns identity confirmation with `consent_required: true` (no medical records).

## 2. Frontend Validation & Rendering (`frontend-vite/src/lib/qr/healthCardQr.ts` & `PatientHealthCardPage.tsx`)
- **Strict Validation (`validateQrPayload`):**
  - Rejects `null`, `undefined`, empty strings, malformed JSON, unsupported `v`, unknown `type`, invalid `pid`, `pid` mismatch against displayed Health ID, or missing `issuer`.
  - Explicitly rejects any payload containing forbidden sensitive fields (`token`, `access_token`, `refresh_token`, `private_key`, `password`, `secret`, `medical_records`, `records`, `phone_number`, `email`, `date_of_birth`, `dob`).
  - Never fabricates a fallback QR payload.
- **Scannable Rendering & Accessibility:**
  - Uses `qrcode` (`^1.5.4`) `QRCode.toDataURL(...)` only when `validateQrPayload` succeeds.
  - Renders `<img alt="Scannable Digital Health Card QR code for Health ID ..." />`, **Download QR** PNG button, **Print Card** button (`print:hidden` action bar), and `role="alert"` / `role="status"` announcements for invalid or unissued payloads.
