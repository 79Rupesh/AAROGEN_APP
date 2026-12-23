# AAROGEN — STAGING-001 Defect & Blocker Register

| Item | Status | Classification | Detail |
|---|---|---|---|
| Docker Engine / WSL runtime | **BLOCKED** | Local Host | `docker` and WSL unavailable locally; Compose & CI configs validated statically via `_StrictSafeLoader`. |
| Live Redis runtime | **BLOCKED** | Local Host | `redis-server` binary missing locally (`tests/integration_redis.py` skipped). |
| External scanners (`bandit`, `semgrep`, `pip-audit`, `cargo-audit`, `gitleaks`, `trivy`) | **NOT EXECUTED** | Local Host | Not installed locally; configured in `.github/workflows/security.yml`. |
| Prometheus / Grafana runtime execution | **NOT EXECUTED** | Local Host | Configuration files & Compose `monitoring` profile validated statically; runtime not deployed. |
| Remote staging deployment & live providers | **BLOCKED** | Organizational | Requires hosting, domain/TLS, and external provider approvals. |
