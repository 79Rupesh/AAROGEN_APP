# AAROGEN Baseline Test Report

| Check | Evidence | Result | Notes |
| --- | --- | --- | --- |
| Python compilation | `python -m compileall -q app` | Passed | No compilation failure. |
| Backend test discovery | `pytest --collect-only -q` | Passed: 71 tests in 0.12s | Python 3.16 event-loop deprecation warnings; two `TestOrder` collection warnings. |
| Frontend production build | `npm run build` | Compilation passed | Next compiled successfully and began type/page collection; execution host did not emit final summary. Final build success is unverified. |
| Docker/Compose | `docker compose ... config` | Blocked | Docker CLI unavailable. |
| Full backend execution | Not run | Intentionally deferred | May mutate configured DB; no disposable PostgreSQL environment was supplied. |
| Playwright E2E | Not run | Blocked | Needs servers/database; static audit found stale branding assertions. |

Required next evidence: disposable PostgreSQL migration/full pytest; Compose build/health checks; corrected Playwright suite; accessibility and viewport checks at 320, 375, 430, 768, 1024, 1366 and 1920px.

