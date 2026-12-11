# AAROGEN — Clean Source Export Guide

## Reproducible Export Script

Script: `scripts/export_clean_source.py`

Run from the repository root:

```powershell
python -u scripts/export_clean_source.py --out ..\aarogen-clean-source-export.zip
```

## Excluded Paths & Sensitive Data Hygiene

- **PostgreSQL raw data & dumps:** `pgdata`, `pgdata_prod`, `postgres_data`, `*.dump`, `*.pgdump`, `*.sqlite`, `*.db`
- **Logs:** `logs/`, `*.log`
- **Environment secrets:** `.env`, `.env.local`, `.env.production`, `.env.staging`, `.env.development`, `.env.*` (except `.env.example`)
- **Private keys & keystores:** `*.pem`, `*.key`, `*.p12`, `*.jks`, `*.keystore`, `*.pfx` (outside `tests/`)
- **Dependencies & build caches:** `.git`, `node_modules`, `.next`, `dist`, `build`, `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.venv`, `venv`, `coverage`, `test-results`, `playwright-report`, `.turbo`, `%SystemDrive%`, `.dart_tool`, `.gradle`, `.idea`, `generated`, `Pods`, `ephemeral`, `.symlinks`, `.plugin_symlinks`, `*.pyc`, `*.pyo`, `*.apk`, `*.aab`, and files `> 5 MB`.

## Verification Evidence (12 December 2026)

- Command: `python -u scripts/export_clean_source.py`
- Output: `Exported 3001 files (3001 central-directory entries), 12.31 MB -> C:\Users\hp\OneDrive\Desktop\Abhi\aarogen-clean-source-export.zip`
- Integrity check (`zipfile.ZipFile.testzip()`): **PASS** (`0` corrupt entries).
