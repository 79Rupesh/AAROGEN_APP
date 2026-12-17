# AAROGEN — SECURITY-002 Findings Remediation

| ID | File & Line | Rule | Actual Behavior & Trust Boundary | Classification | Remediation & Verification |
|---|---|---|---|---|---|
| 1 | `backend/app/phr/file_validation.py:13-17` | `S603` | Spawns `subprocess.run([sys.executable, "-m", "app.phr.file_validation", mime], shell=False)` to isolate untrusted PDF/image parsing from API process. | Hardened isolation construct | Added explicit `ALLOWED_UPLOAD_MIMES` allowlist (`application/pdf`, `image/png`, `image/jpeg`) check before `subprocess.run` + `# noqa: S603`. |
| 2 | `backend/app/phr/models.py:206-209` | `S608` | Sandbox-only DDL/migration helper using module constant `PHR_SCHEMA = "phr_sandbox"`, gated by `ENVIRONMENT == "testing"` and `_test`/`_sandbox` DB name. | False positive (DDL schema identifier) | Confirmed zero user input reaches query; annotated `# noqa: S608` outside SQL string. |
| 3 | `backend/app/phr/object_store.py:164` | `S110` | `except Exception: pass` on `abort_multipart_upload(**ref)` during error cleanup. | Confirmed minor defect (silent cleanup failure) | Replaced `pass` with `logger.warning("Failed to abort multipart upload during cleanup")` while re-raising original exception. |
| 4-6 | `backend/app/schemas/auth.py:27`, `backend/app/services/auth_service.py:249,369` | `S105`/`S106` | `token_type="bearer"` OAuth2 RFC 6749 literal constant. | False positive | Verified non-secret constant; annotated `# noqa: S105` / `# noqa: S106`. |
| 7-23 | `lab-gateway/tests/test_gateway002.py` | `S101` (17x) | Standard `assert` statements inside pytest test suite. | Expected test-only construct | Preserved pytest assertions; excluded `tests/` when gating runtime code (`ruff --select S backend\app lab-gateway\aarogen_gateway` -> **0 errors**, exit `0`). |
