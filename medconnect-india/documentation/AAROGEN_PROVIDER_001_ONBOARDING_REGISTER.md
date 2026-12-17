# AAROGEN PROVIDER-001 ONBOARDING REGISTER

| Category | Existing Adapter | Candidate Provider | Required Ownership & Account Setup | Authorized Test Recipient & Retention | Onboarding Status |
| --- | --- | --- | --- | --- | --- |
| Push (FCM) | `provider_readiness.py` | Firebase Cloud Messaging HTTP v1 | Org-owned Google Cloud/Firebase project, scoped service account | Dedicated synthetic test device; no PII/Health IDs in payload | **BLOCKED** (not enrolled) |
| SMS & OTP | `otp_service.py` | Twilio / Gupshup (DLT India) | Org-owned account, TRAI DLT Entity ID & approved OTP template | Allowlisted test numbers only; 5-min OTP TTL, no plaintext logs | **BLOCKED** (not enrolled) |
| Email (SMTP) | `reset_mail.py` | Approved TLS SMTP Relay (SES / Postmark / Workspace) | Org domain with SPF, DKIM, DMARC & bounce handling | Synthetic test inbox; no medical PDF attachments | **BLOCKED** (not enrolled) |
| Object Storage | `phr/object_store.py` | AWS S3 / S3-compatible (ap-south-1) | Org-owned bucket with BlockPublicAccess, KMS SSE, BucketOwnerEnforced | Synthetic ciphertext only; retention per clinical/legal policy | **BLOCKED** (not provisioned) |
| Managed KMS | `phr/kms.py` | AWS KMS (ap-south-1) | Org-owned CMKs per tenant/environment, IAM least-privilege | Synthetic DEK wrapping; zero patient private keys in KMS | **BLOCKED** (not provisioned) |
| Malware Scanning | `phr/scanning.py` | Private ClamAV / Isolated Cloud Verdict | Private VPC/loopback scanner with current definitions or Ed25519 key | Synthetic EICAR/PDF bytes only; fail-closed on outage | **BLOCKED** (not provisioned) |
