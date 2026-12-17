# AAROGEN PROVIDER-001 COST REGISTER

Note: No commercial accounts were created or billed. Pricing estimates below require live verification against each vendor's official pricing page at the time of procurement and legal/privacy sign-off.

| Provider Category | Expected Usage Model | Official Pricing Source | Recurring Cost Drivers |
| --- | --- | --- | --- |
| Firebase Cloud Messaging (FCM) | Data-only push wakeups (`ref` UUID) | https://firebase.google.com/pricing | FCM transport itself is free; associated Cloud logging/IAM ops |
| SMS / OTP (Twilio / DLT) | Per-OTP message (India `+91` transactional/OTP) | https://www.twilio.com/en-us/sms/pricing/in | Per-segment SMS fee + India DLT template/sender registration |
| SMTP Relay (AWS SES / Postmark) | Password reset & security notices | https://aws.amazon.com/ses/pricing/ | Per-1,000 emails + dedicated IP (if selected) |
| Private S3 Object Storage | Encrypted medical PDFs & documents (`ap-south-1`) | https://aws.amazon.com/s3/pricing/ | GB-month storage + PUT/GET requests + versioning |
| Managed KMS (AWS KMS) | Tenant DEK wrap/unwrap API calls | https://aws.amazon.com/kms/pricing/ | Monthly CMK fee + per-10,000 API requests |
| Malware Scanning (ClamAV / Private) | Self-hosted container or isolated scanner | Internal infra compute | Container/VM compute + definition update bandwidth |
