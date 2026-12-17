# AAROGEN SECURITY-001 — Disaster Recovery Plan

- **Database Backup & Restore:** `pg_dump` / `psql` restore verified on disposable PostgreSQL 18.4 (`BACKEND-001` and `VAULT-002`) preserving 14-digit Health IDs, `legacy_patient_id`, and `patient_public_key`.
- **Document & Key Recovery:** Encrypted document blobs (`VAULT-002`) require synchronized backup of `phr_sandbox` metadata and KMS key custody; patient/doctor X25519 keys rely on user-held PBKDF2/AES-GCM encrypted `.json` backups (no centralized plaintext key escrow).
- **Open Operational Targets:** Formal RPO/RTO SLA approval, automated encrypted off-site backups, and periodic restore drills on production-equivalent volumes remain required before production go-live.
