# AAROGEN PROVIDER-001 SMTP

- **Implementation:** `backend/app/services/reset_mail.py` (`validate_email_recipient`, `send_reset_code_checked`, `send_reset_code`).
- **Hardening:** Rejects `\r`, `\n`, and `\x00` header-injection payloads; enforces `ssl.create_default_context()` TLS and `10s` timeout; prohibits mock mode in `production`; returns `EmailDispatchResult(accepted=False, error_code="SMTP_DELIVERY_FAILED")` without logging reset codes.
- **Live Status:** **BLOCKED** (no approved SMTP relay configured; SPF/DKIM/DMARC domain verification required before live activation).
