# AAROGEN — PRODUCTION-001 Consolidated Approval Register

**MANDATORY STOP:** No external hosting, domain purchase, TLS certificate issuance, merchant onboarding, or public deployment may proceed without explicit authorization for each item below.

| Item | Proposed Provider / Target | Purpose | Est. Cost (INR) | Data Location | Owner & Credentials | Security / Rollback Notes |
|---|---|---|---|---|---|---|
| 1. Cloud Compute, PG & Redis | India-region Managed VM or App Platform + Managed PG/Redis | Host staging/prod API, Web, DB, Redis | ~11,000–33,000/mo | India (Mumbai/Hyderabad) | Business Rep / Cloud Admin | Private VPC for DB/Redis; `pg_dump` + snapshot rollback |
| 2. Private Object Storage & KMS | S3-compatible + KMS (India) | Encrypted medical docs | ~500–3,000/mo | India | Cloud / Security Owner | `BlockPublicPolicy`; patient X25519 keys stay client-held |
| 3. Domain, DNSSEC & WAF | Approved Registrar + Managed WAF | Public portal & API ingress | ~1,500–5,000/mo + ~2,000/yr | Global Edge / India | Domain Owner | DNSSEC + ACME TLS + SPKI pins |
| 4. SMS / OTP & SMTP | DLT-registered Indian SMS + Authenticated SMTP | Patient OTP & notifications | Usage-based | India | Business Rep | Never expose API keys in repo |
| 5. Payment Gateway | Razorpay / Cashfree (India) | Live patient billing & settlements | Per-tx MDR | India | Legal / Finance Rep | Webhook HMAC verification + dual-control refunds |
| 6. App Signing | Google Play Console + OV/EV Authenticode Cert | Production Android & Windows distribution | ~$25 Play + Cert fee | Offline/HSM | Release Owner | Never commit signing keys |
| 7. Local WSL / Docker (Optional) | Microsoft WSL2 + Docker Desktop (or Linux staging VM) | Local container runtime | 0 (or VM cost) | Local PC / Staging | PC Administrator | Previous UAC canceled; use Linux staging VM if preferred |
