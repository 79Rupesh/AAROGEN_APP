# AAROGEN SECURITY-001 — Test Report

All tests executed on disposable/isolated local infrastructure after final edits.

| Command / Suite | Exit Code | Results |
| --- | --- | --- |
| `python -m pytest -v tests/test_security_001_hardening.py tests/test_logging.py` | `0` | `11 passed, 4 warnings in 0.94s` (headers, `no-store`, Argon2id + rehash helper, `ALLOWED_HOSTS` prod guard, clean export exclusions, PII redaction, Nginx log config) |
| `python -u test/run_parity.py --auth004` (PostgreSQL 18.4) | `0` | Python suite `173 passed, 31 skipped, 7 warnings in 110.81s` (`31` intentional skips for `--branch-review` / `--vault002` env); `auth004_clinical_diagnostic.py`: `1 passed`; NestJS parity: `32 passed, 0 failed` |
| `flutter analyze --no-pub` (`apps/android/`) | `0` | `No issues found!` |
| `flutter test --no-pub` (`apps/android/`) | `0` | `31 passed, 2 skipped (opt-in live runners), 0 failed` (includes `security_001_integrity_test.dart`) |
| `npm audit --omit=dev` (`frontend-vite/` & `frontend/`) | `0` | `0` production vulnerabilities in both web apps |
| `python -u scripts/export_clean_source.py` | `0` | `3001` entries (`12.31 MB`), `testzip()` PASS |
