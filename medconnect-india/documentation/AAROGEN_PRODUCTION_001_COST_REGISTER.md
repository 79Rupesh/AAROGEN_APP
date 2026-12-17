# AAROGEN — PRODUCTION-001 Cost Register

**Status:** **ZERO SPEND / NOT PROVISIONED** (No subscriptions, domains, or cloud billing activated)

| Item | Purpose | Est. Recurring (INR/mo) | Est. One-Time (INR) | Approval Required |
|---|---|---|---|---|
| Managed App / Staging VM | Host FastAPI, NestJS, Web, Nginx, Worker | ~4,500 – 15,000 | 0 | PC Owner / Business Rep |
| Managed PostgreSQL + Backups | Isolated DB + WAL + snapshots | ~5,000 – 14,000 | 0 | PC Owner / Business Rep |
| Managed Redis (Private) | Distributed rate limiting | ~1,500 – 4,000 | 0 | PC Owner / Business Rep |
| Object Storage + KMS | Encrypted medical documents | ~500 – 3,000 + egress | 0 | PC Owner / Business Rep |
| Domain + DNSSEC + WAF | Public ingress & TLS | ~1,500 – 5,000 | ~1,000 – 2,500/yr | Domain Owner |
| SMS / Email / Payment Gateway | OTP, notifications, billing | Usage-based | KYC / Merchant onboarding | Legal / Finance Rep |
| Play Console + Authenticode Cert | Production Android & Windows signing | 0 (or annual cert) | ~$25 Play + OV/EV Cert | Legal / Release Owner |
