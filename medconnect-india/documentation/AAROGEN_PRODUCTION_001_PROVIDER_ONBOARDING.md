# AAROGEN — PRODUCTION-001 External Provider Onboarding Register

All live external providers remain **BLOCKED** (synthetic adapters only):

| Provider | Adapter State | Remaining Gap | Owner / Approval Required |
|---|---|---|---|
| **FCM (Push)** | Synthetic outbox adapter | Firebase project, service account JSON, live device token test | App Owner |
| **SMS & OTP** | `MockSMSProvider` | DLT entity/template registration (India), Twilio/MSG91 creds | Business Rep |
| **SMTP Email** | Local test capture | Verified SPF/DKIM/DMARC domain + SMTP credentials | Domain / Ops Owner |
| **Object Storage** | Sandbox/local S3 adapter | Private S3 bucket (`BlockPublicPolicy`), IAM role, lifecycle rules | Cloud Owner |
| **Managed KMS** | Local/DPAPI test envelopes | Cloud KMS CMK ARN & IAM key policy (no universal PHI key) | Security / Cloud Owner |
| **Malware Scanning** | `file_validation.py` subprocess parser | ClamAV/managed AV sidecar on staging | Ops / Security |
| **Payment Gateway** | `SyntheticPaymentGateway` | Merchant KYC, Razorpay/Cashfree webhook secret, live test | Legal / Finance Rep |
