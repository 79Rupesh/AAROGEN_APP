# AAROGEN LAB002 FAILURE ROOT CAUSE

15 December 2026 · TEST ONLY · Production BLOCKED

## Incident and controlled reproduction

The preserved [earlier test log summary](AAROGEN_BACKEND_INTEGRATION_001_TEST_REPORT.md) recorded 9 passes and 1 failure in test_chromium_booking_to_signed_report. Chromium navigation to loopback port 50186 timed out at 30000 ms on /login. The first unchanged full LAB-002 run here returned 10 passed in 240.12 s with exit 0.

```powershell
$env:PYTEST_ADDOPTS='-s -rs'
$env:AAROGEN_CLINICAL005_BROWSER='1'
python -u backend-nest/test/run_parity.py --lab002
```

## Confirmed orchestration defect

The old startup probe accepted the Vite HTML shell before transformed application modules and the login control were ready. Navigation awaited the full load event. An HTML 200 alone did not test those conditions. `backend/tests/lab002_browser.py` now probes module delivery, `frontend-vite/vite.config.ts` warms the test graph and `frontend/e2e/lab002-browser.mjs` checks DOMContentLoaded, HTTP 200 and the actionable login control. The navigation timeout was not lengthened. The API and Vite ports remain separate and the runner requests strict port binding.

The HTTPS2 run measured 722 ms at module readiness and 8070 ms to the first login DOM, with the control visible at 8315 ms. Six more login controls were visible within 505–2292 ms of their individual starts. The run subsequently failed in the desktop phase. This separates a native wait from the original navigation issue.

The historical underlying stall could not be reproduced deterministically. The successful unchanged baseline, repeated correct role redirects and independent readiness probes do not support a persistent bad port or unavailable API. Transient resource contention, network and browser scheduling at the time of the old failure are unresolved. No retrospective CPU trace exists. See the [regression report](AAROGEN_BACKEND_INTEGRATION_001_FIX_TEST_REPORT.md) for subsequent complete runs.

## Final acceptance

The 15 December coordinated HTTPS run passed in 345.12 s including the pinned Android reservation and doctor phases, Windows intake and technician gateway review and the populated restore. The independent unfiltered HTTPS run then returned **10 passed, 4 warnings in 200.37 s**, exit 0. The first login DOM took 2837 ms and its control was interactive at 2993 ms on this last run. The remaining six controls were interactive within 393–574 ms. Windows ran after a 15 second wait for the shared peer window. No rate limit was disabled. The recorded navigation issue did not recur.

This resolves the LAB-002 acceptance failure in the synthetic Windows environment. Reproduction of the historical stall on the original host state remains unavailable.
