# AAROGEN — SECURITY-003 Cloud Architecture

**Status:** Design & Readiness Only (No cloud accounts created; no paid services provisioned)

## Provider-Neutral Target Topology
- **Compute:** Managed Linux container platform or hardened VM pair running `docker-compose` / systemd services (no Kubernetes complexity required at current scale).
- **Database:** Managed PostgreSQL 18.x (or 16+ LTS) with SSL/TLS enforced (`sslmode=verify-full`), automated encrypted daily backups, and separate `medconnect_migrator` vs `medconnect_app_user` (`NOBYPASSRLS`) roles.
- **Cache/Rate Limiting:** Managed private Redis with AUTH + TLS + PostgreSQL fallback.
- **Object Storage & KMS:** Private S3-compatible bucket with SSE-KMS (`PRODUCTION-001` approval required); patient X25519 keys remain client-held (no universal server decryption key).
- **Edge:** Managed DNS (DNSSEC) + Managed WAF + ACME/Managed TLS certificates.
