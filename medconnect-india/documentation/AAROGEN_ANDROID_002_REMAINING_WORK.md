# AAROGEN ANDROID-002 remaining work

| Area | Boundary |
| --- | --- |
| Real SMS delivery | Requires authorization to test an approved nonproduction number, `SMS_PROVIDER=twilio`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_FROM_NUMBER`. Provider API acceptance alone cannot establish handset delivery. |
| Real email delivery | Requires the approved SMTP TLS host, port, authorized sender and test recipient. Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` and `SMTP_USERNAME`/`SMTP_PASSWORD` when authentication is required. A configured test mailbox must confirm receipt. |
| Existing unverified accounts | The profile reflects the stored phone verification state. The current backend has no approved authenticated phone binding or ownership reassignment flow for legacy accounts. Use an independently reviewed identity process for any such workflow. |
| Branch Admin | Requires a server-issued branch-scoped grant in the mobile authorization contract. Current lab membership and doctor roles cannot confer it. |
| Physical-device acceptance | Requires an approved device and Android test matrix. |
| NestJS rollout | Apply the updated column allowlist from `backend-nest/prisma/auth-reader-grants.sql` to the existing read-only role through the approved schema-owner rollout. The disposable parity run applied this template only to its own cluster. |
| ANDROID-003 | Expand the patient app, including Health ID, bookings, consent and medical history, with synthetic data and existing authorization. Keep live delivery acceptance separately tracked before production release. |

Production clinical activation, signing and Play Store release are later milestones.

