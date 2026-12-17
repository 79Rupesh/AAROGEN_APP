# AAROGEN — SECURITY-002 Scan Results

## Executed Scanners
1. **Ruff Security (`ruff.exe check --no-cache --select S backend\app lab-gateway`):**
   - Total: `23` findings (exit `1` due to findings).
   - `backend\app`: 6 findings (`S603` `phr/file_validation.py:14`, `S608` `phr/models.py:206`, `S110` `phr/object_store.py:164`, and 3 `S105`/`S106` `token_type="bearer"` false-positives in `schemas/auth.py:27`, `services/auth_service.py:249,369`).
   - `lab-gateway`: 17 findings (`S101` `assert` in `lab-gateway/tests/test_gateway002.py` test file; 0 findings in non-test gateway runtime code).
2. **NPM Dependency Audits (`npm audit --omit=dev`):**
   - `frontend-vite`: `found 0 vulnerabilities` (exit `0`).
   - `frontend`: `found 0 vulnerabilities` (exit `0`).
   - `apps/desktop`: `found 0 vulnerabilities` (exit `0`).
3. **Rust Clippy (`cargo clippy --offline -- -D warnings` in `apps/desktop/src-tauri`):**
   - Exit `0` (0 warnings/errors).
4. **Flutter Analyzer (`flutter.bat analyze --no-pub` in `apps/android`):**
   - `No issues found!` (exit `0`).
5. **Unavailable Scanners (`NOT_FOUND` on host):**
   - `bandit`, `semgrep`, `gitleaks`, `pip-audit`, `cargo-audit` are not installed on this workstation.
