# AAROGEN PROVIDER-001 CONFIGURATION

Extended `Settings` in `backend/app/core/config.py` and documented sanitized placeholders in `backend/.env.example`:
- `EMAIL_PROVIDER` (`mock` | `smtp`), `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_USERNAME`, `SMTP_PASSWORD`
- `SMS_PROVIDER` (`mock` | `twilio`), `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`
- `FCM_PROVIDER` (`disabled` | `synthetic` | `fcm_v1`), `FCM_PROJECT_ID`
- `OBJECT_STORAGE_PROVIDER` (`local` | `s3`), `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_REGION`
- `KMS_PROVIDER` (`local_test` | `aws_kms`), `KMS_ENDPOINT_URL`
- `MALWARE_SCANNER_PROVIDER` (`disabled` | `clamav` | `cloud_verdict`), `CLAMAV_SOCKET_PATH`, `CLOUD_SCANNER_ENDPOINT`
- `PROVIDER_CALLBACK_SIGNING_SECRET`

`TEST_ONLY` integration jobs (`AAROGEN_INTEGRATION=TEST_ONLY`) reject any non-mock/live provider settings and ignore developer `.env` files.
