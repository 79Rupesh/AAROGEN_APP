# AAROGEN — SECURITY-003 Secret Scan

- **Local Source Scan:** Scanned `5,255` non-binary source, config, `.env.example`, CI workflow, and infrastructure files (excluding `.git`, `node_modules`, `.next`, `target`, `build`, `dist`, `certs`, `pgdata`) for AWS keys, private key headers (`RSA`/`EC`/`OPENSSH`/`PGP`/`DSA`), GitHub PATs, Stripe/Razorpay live keys, and Google API keys -> **`0` hits (`SECRET_SCAN_HITS: 0`)**.
- **Clean Export Exclusion Test:** `pytest -q scripts\test_export_clean_source.py` -> `3 passed, 73 subtests passed` (verifies exclusion of `.env`, keys, DB dumps, logs, and caches).
- **Gitleaks (`gitleaks`):** Binary `NOT_FOUND` locally; full Git-history scan (`fetch-depth: 0`) configured in `.github/workflows/security.yml`.
