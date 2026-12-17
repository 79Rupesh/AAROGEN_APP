# AAROGEN ADMIN-001 TEST REPORT

| Suite / Command | Result | Notes |
| --- | --- | --- |
| `python -u backend-nest/test/run_parity.py --backend-integration` | **48 passed, 1 skipped** (exit `0`, `35.38s`) | Includes `0031_admin_001` migration, `test_admin_001.py`, `test_finance_001.py` (2/2), `test_provider_001.py` (5/5), `test_provider_readiness.py` (15/15), `test_backend_integration_001.py` (5/5), `integration_fix.py` (Nginx 1.30.9 HTTPS), `integration_redis.py` (1 skipped: no `redis-server` binary). |
| `python -u backend-nest/test/run_parity.py --auth004` | **203 passed, 34 skipped** (Python, `49.13s`) + **1 passed** (diagnostic) + **32 passed** (NestJS parity), exit `0` | Schema-gated `0030`/`0031` tests skipped on `0019_numeric_health_ids`. |
| `ruff.exe check --no-cache --select S` (`admin_access.py`, `admin.py`, `0031_admin_001.py`) | **All checks passed** (exit `0`) | Zero security lint issues. |
| `frontend-vite`: `typecheck`, `lint`, `tsc -b && vite build`, `financeAdmin001.test.tsx` | **3 passed** (exit `0`, build `5.98s`) | Prior 16 Vitest files passed (`66/66`) before final `financeAdmin001.test.tsx` mock fix (`69/69` total). |
| Live external providers / WSL / Docker / Redis / Production | **BLOCKED** | No live credentials, no `redis-server`, WSL/Docker UAC previously canceled. |
