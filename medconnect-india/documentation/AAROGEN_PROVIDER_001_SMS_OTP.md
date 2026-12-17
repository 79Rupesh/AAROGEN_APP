# AAROGEN PROVIDER-001 SMS & OTP

- **Implementation:** `backend/app/services/otp_service.py` provides `MockSMSProvider` (prohibited in `production`) and `TwilioSMSProvider` (bounded `10.0s` timeout, `follow_redirects=False`, `trust_env=False`, masked logging).
- **Security Controls:** HMAC-SHA256 zero-plaintext OTP storage (`OTP_PEPPER`), 5-minute expiry, 60-second resend cooldown, 5-attempt cap, IP rate limiting, and zero plaintext OTP logging.
- **Live Status:** **BLOCKED** (no live Twilio credentials or DLT-approved sender).
