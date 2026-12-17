# AAROGEN — SECURITY-003 Backup & Disaster Recovery

- **Verified Foundation:** Synthetic PostgreSQL 18.4 backup & restore, V1/V2 Ed25519 signature preservation, financial ledger integrity, and `0031_admin_001` migration consistency verified across `run_parity.py --backend-integration` (`48 passed, 1 skipped`) and `--lab002` (`10 passed`).
- **Target Policy (`PRODUCTION-001` targets until demonstrated on live staging):**
  - Encrypted daily automated PostgreSQL snapshots + WAL archiving + versioned private object storage backups.
  - Separate backup-operator credentials (no deletion by app runtime).
  - Target RPO <= 15 minutes, target RTO <= 2 hours (targets only until live staging restore drill is executed).
  - Patient X25519 recovery remains dependent on patient-held keystore backups.
