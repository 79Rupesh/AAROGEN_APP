# MedConnect India — Environment Configuration & Secrets Management

## Configuration Architecture

MedConnect India uses Pydantic Settings (`app.core.config.Settings`) to validate all environment configurations at application startup. Insecure defaults are strictly blocked in production mode.

---

## Environment Variables Reference

| Variable | Type | Default (Dev) | Production Requirement | Description |
| :--- | :--- | :--- | :--- | :--- |
| `ENVIRONMENT` | String | `development` | `production` | Execution environment (`development`, `testing`, `production`). |
| `DEBUG` | Boolean | `true` | `false` | Enables verbose debugging and OpenAPI Swagger docs. Must be `false` in production. |
| `DATABASE_URL` | String | `postgresql+psycopg://...` | Required (Secure URI) | PostgreSQL connection string using the restricted runtime role (`medconnect_app_user`). |
| `SECRET_KEY` | String | (Random dev key) | Required (>= 64 hex chars) | Server signing key for JWT session tokens. |
| `OTP_PEPPER` | String | (Random dev pepper) | Required (>= 64 hex chars) | Cryptographic pepper for HMAC-SHA256 hashing of OTP codes and blind indexes. |
| `OTP_EXPIRY_SECONDS` | Integer | `300` | `300` (5 minutes) | Expiration window for issued OTP verification challenges. |
| `OTP_RESEND_COOLDOWN_SECONDS` | Integer | `60` | `60` (1 minute) | Mandatory cooldown period before a new OTP can be requested. |
| `OTP_MAX_ATTEMPTS` | Integer | `5` | `5` | Maximum incorrect verification attempts before code is invalidated. |
| `SMS_PROVIDER` | String | `mock` | `twilio` | Active SMS provider. Must NOT be `mock` in production environments. |
| `TWILIO_ACCOUNT_SID` | String | `""` | Required if `twilio` | Twilio Account SID. |
| `TWILIO_AUTH_TOKEN` | String | `""` | Required if `twilio` | Twilio Auth Token. |
| `TWILIO_FROM_NUMBER` | String | `""` | Required if `twilio` | Approved Twilio SMS sender number or Alphanumeric Sender ID. |

---

## Production Security Guards

In `app.core.config`, the following assertions run at application initialization:
```python
if self.ENVIRONMENT == "production":
    if self.SMS_PROVIDER.lower() == "mock":
        raise ValueError("CRITICAL SECURITY ERROR: SMS_PROVIDER cannot be 'mock' in production.")
    if len(self.OTP_PEPPER) < 32:
        raise ValueError("CRITICAL SECURITY ERROR: OTP_PEPPER must be at least 32 characters in production.")
    if self.DEBUG is True:
        raise ValueError("CRITICAL SECURITY ERROR: DEBUG must be False in production.")
```

---

## Pepper & Key Rotation Procedures

1. **OTP Pepper Rotation**:
   - The OTP pepper (`OTP_PEPPER`) can be rotated during scheduled maintenance windows.
   - Because OTPs have a maximum 5-minute lifespan (`OTP_EXPIRY_SECONDS=300`), rotating the pepper invalidates in-flight unverified OTPs while having zero effect on permanent patient records or historical data.
2. **Blind Index Pepper Rotation**:
   - If the blind index pepper is rotated, a background migration job must recompute `blind_index_phone` for all rows in `global_patients`.
