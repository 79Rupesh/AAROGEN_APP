# AAROGEN — SECURITY-003 Network Architecture

## Segmented Zones (Deny-by-Default)
- **DMZ / Ingress Tier:** Managed WAF + Nginx reverse proxy (`443/tcp` HTTPS only; `80/tcp` redirect/health).
- **Application Tier (Private Subnet):** FastAPI (`8000/tcp`), NestJS (`4000/tcp`), Vite/Next.js (`8080/tcp` / `3000/tcp`), Notification Outbox Worker (egress-only to approved SMS/SMTP).
- **Data Tier (Isolated Private Subnet, No Public IP):** PostgreSQL 18.4 (`5432/tcp` from App/Migrator only), Redis 7.4 (`6379/tcp` from App only, `requirepass` + ACL).
- **Admin & Ops Access:** Bastion / Zero-Trust VPN + TOTP MFA + `/admin/*` restricted by `admin_role_grants`.
- **Private Object Storage:** Private VPC endpoint / IAM-scoped bucket, public access blocked (`BlockPublicAcls`, `BlockPublicPolicy`).
