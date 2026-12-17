# AAROGEN — PRODUCTION-001 Security Report

- **Ruff Runtime SAST:** `ruff.exe check --no-cache --select S backend\app lab-gateway\aarogen_gateway` -> `0` errors (`exit 0`).
- **Rust Clippy & Tests:** `cargo clippy --offline -- -D warnings` (exit `0`), `9/9` Rust tests pass (including `RECEPTIONIST` denial on `FinanceLedger`/`FinanceRefundApprove`).
- **NPM Production Audits:** `0` vulnerabilities across `frontend-vite`, `frontend`, and `apps/desktop`.
- **Database & RLS:** PostgreSQL 18.4 (`0031_admin_001`), `FORCE RLS`, `medconnect_app_user` (`NOBYPASSRLS`), `aarogen_auth_reader` read-only.
- **Unavailable / Blocked Controls:** `bandit`, `semgrep`, `gitleaks`, `pip-audit`, `cargo-audit`, `trivy` (`NOT_FOUND` locally); Docker Engine, WSL, live Redis, hosted WAF, KMS, and live providers (`BLOCKED`).
