# LAB-002 · test report

The LAB-002 runner exited 0 on PostgreSQL 18.4 with **4 passed, 4 warnings**. It executed upgrade → downgrade → upgrade. The three API scenarios cover final-slot concurrency, identity and immutable prices, duplicate check-in, home assignment, rescheduling, RLS, revocation, closure and injected event-write failure. The fourth test ran Playwright Chromium through Vite and FastAPI with two logged-in accounts. It completed booking, check-in, collection, invoice and payment. It checked that no draft report appeared. Signed release for this booking is pending.

| Directory | Executed command | Result |
|---|---|---|
| backend-nest | python -u test/run_parity.py --lab002 | 0, 4 passed |
| backend-nest | python -u test/run_parity.py --branch-review | 0, 6 passed at takeover |
| backend-nest | python -u test/run_parity.py --vault002 | 0, 98 passed, public catalog unchanged |
| backend-nest | python -u test/run_parity.py --auth004 | 0 on the final rerun. Python 162 passed, 31 skipped and 7 warnings. Independent clinical diagnostic 1 passed. Nest parity 32 passed with zero skips. Cluster stopped. |
| backend-nest | npm run prisma:validate | 0 |
| frontend | npx --no-install tsc --noEmit and npm run lint | Both 0 |
| frontend-vite | npm run typecheck and npm run lint | Both 0 |
| frontend-vite | npx --no-install vitest run --no-file-parallelism | 0, 62 passed across 14 files at takeover and after the portal edits |
| frontend-vite | npm run build | 0, 1,719 modules transformed. Vite reported a JavaScript chunk above 500 kB |
| backend | python -m alembic heads | 0, 0021_lab_booking_sandbox |
| backend | python -m mypy --follow-imports=silent --ignore-missing-imports app/booking | 0 |
| backend | python -m ruff check app/booking tests/lab002_acceptance.py tests/lab002_browser.py alembic/versions/0021_lab_booking_sandbox.py | 0 |

Earlier attempts hit Windows restricted-token and esbuild path access failures. The first migration implementation also failed on a custom PostgreSQL function setting. It was corrected and the clean upgrade/downgrade/upgrade passed. The full clinical release chain and live provider delivery are outside the successful test count.
