# AAROGEN — PRODUCTION-001 Hosting Comparison

*Note: Indicative ranges only; no cloud account created and no live vendor quotes obtained.*

| Dimension | Managed Virtual Server (Single/Pair Linux VM + Docker Compose) | Managed App / Container Platform + Managed DB/Redis |
|---|---|---|
| **India Residency** | Available (Mumbai / Hyderabad / Pune regions across major clouds) | Available (Mumbai / Hyderabad regions) |
| **Network Security** | VPC/Security Groups + host firewall + Nginx TLS | Managed VPC + PrivateLink/SG + Managed WAF |
| **PostgreSQL & Redis** | Self-managed in Compose or paired Managed DB | Managed PostgreSQL 16/18 + Managed Redis (automated backups & Multi-AZ) |
| **Operational Overhead** | Higher (OS patching, PG/Redis upgrades, TLS renewal) | Lower (managed DB failover, automated snapshots, zero-downtime deploys) |
| **Estimated Monthly Range** | ~INR 4,500 – 12,000/mo (pilot) | ~INR 14,000 – 35,000/mo (managed DB + Redis + WAF + S3/KMS) |
| **Exit / Migration** | Standard PostgreSQL `pg_dump`/WAL + S3 + Docker Compose (`docker-compose.staging.yml`) | Standard PostgreSQL + S3; zero Kubernetes lock-in |
