# AAROGEN — SECURITY-003 Firewall Policy

## Default Posture
- **Global Windows Host Firewall:** Unchanged (per safety rule).
- **Target Staging/Production Rules (Deny-by-Default):**
  - Inbound Public -> WAF/Nginx: `443/tcp` ONLY.
  - Inbound Nginx -> App Tier: `8000/tcp`, `4000/tcp`, `3000/tcp`, `8080/tcp` from Nginx security group only.
  - Inbound App Tier -> Data Tier: `5432/tcp` (PostgreSQL) and `6379/tcp` (Redis) from App Tier security group only.
  - Inbound Public -> PostgreSQL, Redis, Workers, Monitoring: **DENIED**.
  - Outbound Workers -> Approved SMS/SMTP/Object-Storage endpoints via egress allowlist (`443/tcp` / `465/tcp`).
