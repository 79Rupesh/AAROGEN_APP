# AAROGEN SECURITY-001 — Security Scan Report

| Tool | Scope | Status / Exit Code | Result |
| --- | --- | --- | --- |
| `npm audit --omit=dev` | `frontend-vite/` | Exit `0` | `0` production vulnerabilities |
| `npm audit --omit=dev` | `frontend/` | Exit `0` | `0` production vulnerabilities |
| `flutter analyze --no-pub` | `apps/android/` | Exit `0` | `No issues found!` |
| `export_clean_source.py` + `testzip()` | Source export | Exit `0` | `3001` entries, `12.31 MB`, `0` secrets/keys/pgdata/apks |
| `bandit`, `pip-audit`, `semgrep`, `gitleaks`, `trivy` | Python / Repo / Containers | `NOT_FOUND` locally | Must be executed in CI/CD before production release |
| `OWASP ZAP`, `MobSF` | Dynamic web & APK | Not executed | Pending staging environment & release APK |
