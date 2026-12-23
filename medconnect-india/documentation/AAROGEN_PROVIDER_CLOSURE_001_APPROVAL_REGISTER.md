# AAROGEN — PROVIDER-CLOSURE-001 External Provider Approval Register

All live external provider integrations remain **BLOCKED** pending explicit organizational ownership, commercial approval, and authorized staging/production credentials.

| Provider | Owner / Approval | Required Credentials (Out-of-Band) | Data Categories | Residency / Security | Rollback |
|---|---|---|---|---|---|
| Firebase Cloud Messaging (`fcm_v1`) | Platform Engineering + Security Lead | `FCM_PROJECT_ID`, `FCM_SERVICE_ACCOUNT_JSON` (RS256 service account) | Opaque notice UUID + device token (zero PHI) | Verified HTTPS, short-lived OAuth2 token, device revocation on logout | Switch `FCM_PROVIDER=disabled` |
| Twilio Programmable SMS (`twilio`) | Platform Engineering + Compliance | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` | E.164 phone + short-lived OTP (zero medical data) | TLS 1.2+, `X-Twilio-Signature` HMAC-SHA1, zero OTP logging | Switch `SMS_PROVIDER=mock` (non-prod) or disable OTP dispatch |
| SMTP Relay (`smtp`) | Infrastructure + Security Lead | `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_USERNAME`, `SMTP_PASSWORD` | Recipient email + single-use reset code (zero PHI) | STARTTLS/SMTPS `ssl.create_default_context()`, header-injection guard | Switch `EMAIL_PROVIDER=mock` (non-prod) or disable reset relay |
| Private S3 Storage (`s3`) | Cloud Infra + Privacy Officer | Dedicated private bucket, IAM role/keys, `S3_ENDPOINT_URL` (`https://`) | Encrypted `vault2` ciphertext blobs | `PublicAccessBlock`, `BucketOwnerEnforced`, HTTPS-only policy, versioning, `<=300s` presigned URLs | Revoke IAM policy / keep `OBJECT_STORAGE_PROVIDER=local` in staging |
| Managed KMS (`aws_kms`) | Security Architect + Privacy Officer | `KMS_ENDPOINT_URL` (`https://`), per-tenant CMK ARNs (`TenantKeys`) | 32-byte DEK wrap/unwrap with `vault2` context | No CMK export, no auto-delete, versioned key registry | Disable new wraps; keep existing versions for authorized unwrap |
| Malware Scanner (`clamav` / `cloud_verdict`) | Security Lead | `CLAMAV_SOCKET_PATH` or `CLOUD_SCANNER_ENDPOINT` + Ed25519 `verdict_key` | Uploaded PDF/PNG/JPEG bytes | Quarantine until explicit `CLEAN` verdict; 64 MiB + MIME + parser isolation | Fail-closed (`UNAVAILABLE`) blocks release |
| Payment Merchant Gateway | Finance + Legal + Security | Approved merchant ID, API secret, webhook signing secret | Invoice ID, minor-unit INR amount, tx/refund refs (no PAN/CVV/UPI PIN) | `pg_advisory_xact_lock`, durable nonces, MFA-gated refunds | Switch to `DISABLED` / halt online checkout |
