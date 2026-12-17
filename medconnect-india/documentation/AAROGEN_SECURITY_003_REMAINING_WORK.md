# AAROGEN — SECURITY-003 Remaining Work

1. **Docker Engine, WSL & Live Redis:** Blocked on local workstation (administrator elevation previously canceled; `docker` & `redis-server` `NOT_FOUND`).
2. **Additional Local Scanners:** `bandit`, `semgrep`, `gitleaks`, `pip-audit`, `cargo-audit`, `trivy`, `syft` not installed locally (Bandit, `pip-audit`, and Gitleaks are configured in `.github/workflows/security.yml`).
3. **Physical Device & Hardware Acceptance:** Physical Android device (universal ARM64/ARMv7 build), physical clinical analyzers, barcode scanners, and thermal/laser printers remain `NOT EXECUTED`.
4. **Interactive Windows Desktop GUI Click-Through:** Installed EXE/NSIS interactive GUI financial click-through remains `NOT EXECUTED` (IPC & RBAC verified via Rust unit tests & Vitest).
5. **Cloud, Domain, TLS ACME, WAF, KMS, Live Providers & Production Signing:** Deferred to **PRODUCTION-001** pending explicit owner authorization.
