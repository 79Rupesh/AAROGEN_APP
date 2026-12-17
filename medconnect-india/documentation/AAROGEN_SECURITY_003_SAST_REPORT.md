# AAROGEN — SECURITY-003 SAST Report

| Tool | Scope | Command / Outcome | Status |
|---|---|---|---|
| **Ruff (`ruff.exe`)** | `backend/app`, `lab-gateway/aarogen_gateway` | `ruff.exe check --no-cache --select S backend\app lab-gateway\aarogen_gateway` -> **All checks passed! (0 errors, exit 0)** | `VERIFIED` |
| **Ruff (`ruff.exe`)** | `lab-gateway/tests/test_gateway002.py` | 17x `S101` pytest `assert` statements (expected test-only constructs). | `VERIFIED (Test-Only)` |
| **Rust Clippy** | `apps/desktop/src-tauri` | `cargo clippy --offline -- -D warnings` -> exit `0` | `VERIFIED` |
| **Flutter Analyzer** | `apps/android` | `flutter analyze --no-pub` -> `No issues found!` | `VERIFIED` |
| **ESLint & TypeScript** | `frontend-vite`, `frontend` | `npm run lint` + `tsc` -> exit `0` | `VERIFIED` |
| **Bandit / Semgrep** | Python / Polyglot | Not installed locally (`NOT_FOUND`); configured in `.github/workflows/security.yml` | `NOT EXECUTED (Local)` |
