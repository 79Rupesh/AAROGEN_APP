# AAROGEN — SECURITY-003 CI/CD Security

**Configuration:** `.github/workflows/security.yml` (verified YAML syntax; hosted GitHub Actions execution not triggered locally)
- **Least Privilege:** Top-level and job-level `permissions: contents: read`; `actions/checkout@v4` with `persist-credentials: false`.
- **Pipeline Stages:**
  1. `python-and-export-security`: `ruff --select S` (runtime), `bandit -r ... -ll`, `pip-audit`, `cyclonedx-py` SBOM, `export_clean_source.py` + SHA-256, 14-day artifact retention.
  2. `web-and-desktop-supply-chain`: `npm audit --omit=dev` across `frontend-vite`, `frontend`, `backend-nest`, `apps/desktop`; `frontend-vite` typecheck/lint/test/build; `npm sbom --sbom-format=cyclonedx --omit=dev`.
  3. `secret-scan`: `gitleaks/gitleaks-action@v2` (`fetch-depth: 0`).
  4. `controlled-release-gate`: `environment: staging-approval` manual approval gate on `main` (zero automatic production deployment).
