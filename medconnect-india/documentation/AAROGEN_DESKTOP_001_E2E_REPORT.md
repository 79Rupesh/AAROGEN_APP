# Windows native acceptance | VERIFIED WITH LIMITATIONS

13 December 2026. Local Windows x64, WebView2 158.0.4370.61. The harness starts an actual executable and connects Playwright only to its loopback WebView2 diagnostic channel. The Python fixture verifies the listener belongs to the child process before sending synthetic input. No production server. uvicorn hosts the existing backend/app/booking/app.py create_app with a new isolated database and restricted runtime role. Secrets are passed to the test driver over pipes. No desktop database client.

Run the commands in apps/desktop/README.md with AAROGEN_DESKTOP001_ONLY=1, PYTEST_ADDOPTS="-k test_desktop" and AAROGEN_DESKTOP_TEST_EXE set to the applicable executable. The selected test was run twice against the final package versions. The independent contracts test ran separately. Commands exited 0. Both native sessions and the test servers closed.

| Observation | Installed NSIS payload | Standalone verified EXE |
|---|---:|---:|
| Pytest | 1 passed, 1 deselected, 69.76 s | 1 passed, 1 deselected, 100.44 s |
| Local WebView first observed ms | 737 | 2461 |
| Login form readiness upper bound ms | 2328 | 3905 |
| First receptionist dashboard ms | 951 | 1061 |
| Owner dashboard ms | 898 | 362 |
| Collection dashboard ms | 899 | 234 |
| Pathologist dashboard ms | 982 | 234 |
| Technician dashboard ms | 858 | 224 |
| Inbox ms | 937 | 271 |
| Native RSS bytes at inbox | 41,259,008 | 36,823,040 |
| Child process RSS sum bytes | 421,392,384 | 415,297,536 |

These are individual debug observations, including automation delays, with different background activity. Child working sets may share pages. No release benchmark. The branch admin selection rendered its invoice panel without separate timing.

## What was exercised

- Native process start, local branded logo loaded, navigation attempt to a reserved external test host blocked, filesystem IPC, unauthorized sign command and extra command fields rejected.
- Password login, required second factor before workspace, existing single-use recovery codes, session refresh, explicit logout, denied subsequent identity access and server-side revocation verified. The standalone pass also used a live six-digit TOTP from the synthetic collector's enrollment in the next time step. Enrollment secret stayed in the isolated Python fixture.
- Owner, explicitly assigned admin, receptionist, phlebotomist, pathologist and technician workspaces. Real synthetic booking row and workflow. Inbox rows, read action, server-confirmed route to work and settings. Scoped lists rendered. Empty bench, review or collection lists do not exercise every populated detail field.
- Account switch, suspension, deterministic denial of a different branch and an unowned laboratory ID, revoked session and loss of server. No prior data table visible after the offline transition. The separate notification suite verifies another actual tenant. No claim of live hardware or workstation approval.

The first diagnostic process used the superseded pre-MAC binary, passed the UI sequence but exited 1 during teardown with a locked WebView profile. The test harness now requests normal window close for the matching process only, waits for WebView children, and then releases the temporary directory. The two final runs completed cleanup. Browser-only offline component tests and the backend contract test are recorded in TEST_REPORT. Desktop settings writes, recovery delivery, all populated clinical tables, long-duration lock timing and production HTTPS remain separate acceptance items.
