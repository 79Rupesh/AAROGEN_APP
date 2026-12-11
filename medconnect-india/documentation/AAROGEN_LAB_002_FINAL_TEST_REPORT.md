# LAB-002 final verification

Run the Python commands from `backend-nest`. The runner verifies PostgreSQL utilities and creates loopback databases with restricted application credentials. Set `PG_BINDIR` to `D:\Program Files\PostgreSQL\18\bin` on this workstation. Run each npm command from its respective frontend folder.

| Command | Exit | Result |
| --- | --- | --- |
| `python -u test/run_parity.py --lab002` | 0 | Eight passed, four warnings in 118.98 seconds. Includes Chromium with a real branch control run and doctor PDF decryption. Upgrade, empty downgrade to 0020, re-upgrade and populated 0023 snapshot and binding preservation succeeded. |
| `python -u test/run_parity.py --auth004` | 0 | Python 162 passed, 31 skipped and seven warnings in 299.44 seconds. Independent clinical diagnostic 1 passed and four warnings in 0.59 seconds. Nest parity 32 passed and zero skipped in 39.78 seconds. |
| `python -u test/run_parity.py --branch-review` | 0 | Six passed and five warnings in 36.63 seconds. |
| `python -u test/run_parity.py --vault002` | 0 | 98 passed and four warnings in 463.41 seconds. |
| Vite `npm run typecheck` | 0 | Passed. Direct application compile `npx tsc -p tsconfig.app.json --noEmit` also passed. |
| Vite `npm run lint` | 0 | Zero errors and warnings after the viewer cleanup ref change. |
| Vite `npm run build` | 0 | Passed in 58.49 seconds. Vite reported a JavaScript bundle size warning. |
| Vite `npx vitest run --no-file-parallelism --testTimeout=15000` | 0 | 63 passed across 15 files in 544.20 seconds. |
| Next.js `npx tsc --noEmit` | 0 | Passed. |
| Next.js `npm run lint` | 0 | No lint errors or warnings. The existing Next CLI deprecation message appeared. |

An earlier concurrent Vite run had three Patient Portal Testing Library wait failures. The rerun passed all 63 tests. The new QC form briefly failed lint because of a JSX closing brace. The corrected form passed TypeScript, lint, build and browser acceptance.

AUTH-004 environment-specific skips are documented in the skip matrix. VAULT uses its separate supported runner. The optional AUTH-003 Next.js Chromium scenario was outside this run. [Skip matrix](AAROGEN_AUTH004_REGRESSION_001_SKIPPED_TESTS.md) · [Laboratory Chromium run](AAROGEN_LAB_002_FINAL_E2E_REPORT.md)
