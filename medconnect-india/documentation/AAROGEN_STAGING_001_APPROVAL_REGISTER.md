# AAROGEN — STAGING-001 External Approval Register

All external infrastructure, hosting, and live provider enrollments require explicit approval from an authorized adult organizational representative.

| Category | Purpose | Estimated Resources | Residency / Security | Approval Required | Rollback |
|---|---|---|---|---|---|
| Hosting & Private Network (VPN/Zero-Trust) | Private Ubuntu LTS staging host | 4 vCPU, 8 GiB RAM, 80 GiB SSD | India region; no public DB/Redis/metrics | Infra + Security Lead | Tear down staging VM/VPN |
| Domain & TLS Certificates | Staging HTTPS origin & SPKI pins | 1 subdomain + automated TLS | TLS 1.2/1.3, HSTS, SPKI pin rotation | Security + Domain Owner | Revoke cert / DNS record |
| Managed PostgreSQL 18.4 & Backups | Authoritative staging DB + encrypted dumps | 2 vCPU, 4 GiB RAM, 40 GiB + backup bucket | `FORCE RLS`, role separation, no CMK export | DBA + Privacy Officer | Restore from `pg_dump -Fc` |
| Managed Redis | Rate limiting & ephemeral cache | 1 vCPU, 512 MiB RAM | Auth required, private subnet, no PHI | Infra Lead | Disable Redis / fallback |
| Private S3 + Managed KMS | `vault2` encrypted documents & DEK wrap | Private bucket + per-tenant CMK | `PublicAccessBlock`, HTTPS-only, no CMK export | Security + Privacy Officer | Keep `local` in test |
| Messaging (FCM, Twilio, SMTP) | Push, OTP SMS, reset email | Low-volume staging quota | Zero PHI in payloads; signature checks | Compliance + Finance | Set `DISABLED` / `mock` |
| Payment Merchant Sandbox | Controlled sandbox checkout/refund | Synthetic/sandbox merchant account | Minor-unit accounting, MFA refunds | Finance + Legal | Disable online checkout |
| Monitoring & Security Assessment | Private Prometheus/Grafana + VAPT | 1 vCPU, 1 GiB RAM + external pentest | Authenticated loopback/VPN only | Security Lead | Disable monitoring profile |
| Production Signing Keys | Play App Signing / Windows Authenticode | Org keystore + EV code-signing cert | Hardware-backed / HSM custody | Authorized Org Officer | Revoke compromised cert |
