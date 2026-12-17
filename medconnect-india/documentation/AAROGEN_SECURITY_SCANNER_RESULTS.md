# AAROGEN — Security Scanner & Supply-Chain Results (SECURITY-001-FIX)

Date: 2026-12-12  
Scope: Local Windows workstation + CI security workflow (`.github/workflows/security.yml`)

## 1. Local Scanner Availability & Execution

| Scanner | Purpose | Local Status | Result / Notes |
| --- | --- | --- | --- |
| `bandit` | Python SAST (`backend/`) | **NOT EXECUTED** (binary not installed on Windows host) | Configured in `.github/workflows/security.yml` (`bandit -r backend/app -ll -ii`) |
| `pip-audit` | Python dependency CVE audit | **NOT EXECUTED** (binary not installed on Windows host) | Configured in `.github/workflows/security.yml` (`pip-audit -r backend/requirements.txt`) |
| `semgrep` | Multi-language SAST | **NOT EXECUTED** (binary not installed on Windows host) | Recommended for CI / staging runner |
| `gitleaks` | Git secret scanning | **NOT EXECUTED** (binary not installed on Windows host) | Configured in `.github/workflows/security.yml` (`gitleaks/gitleaks-action@v2`) |
| `trivy` | Container & filesystem CVE scan | **NOT EXECUTED** (binary not installed on Windows host) | Recommended for Docker image CI |
| `OWASP ZAP` | Dynamic web/API scan | **NOT EXECUTED** (not installed on Windows host) | Recommended against isolated staging environment |
| `MobSF` | Android static/dynamic APK scan | **NOT EXECUTED** (not installed on Windows host) | Recommended for `AAROGEN-SECURITY-001-FIX-debug.apk` |
| `npm audit --omit=dev` (`frontend-vite`) | Node production dependency audit | **EXECUTED** (SECURITY-001 baseline, `package.json` unchanged) | Exit `0` (0 production vulnerabilities) |
| `npm audit --omit=dev` (`frontend`) | Node production dependency audit | **EXECUTED** (SECURITY-001 baseline, `package.json` unchanged) | Exit `0` (0 production vulnerabilities) |
| `flutter analyze --no-pub` | Dart/Flutter static analysis | **EXECUTED** (post-edit) | Exit `0` — `No issues found!` |
| `scripts/export_clean_source.py` | Secret/data exclusion export gate | **EXECUTED** (post-edit) | Exit `0` — `1146` files, `4.61 MB`, `ZIP testzip() integrity check: PASS` |

## 2. CI Security Gate Implementation

Created `.github/workflows/security.yml` covering:
- `backend-security`: `bandit -r backend/app -ll -ii` and `pip-audit -r backend/requirements.txt`
- `frontend-security`: `npm audit --omit=dev` in `frontend-vite` and `frontend`
- `secret-scan`: `gitleaks/gitleaks-action@v2`
- `export-hygiene`: `python scripts/export_clean_source.py`
