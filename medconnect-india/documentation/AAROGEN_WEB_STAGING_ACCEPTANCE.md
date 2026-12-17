# AAROGEN WEB STAGING ACCEPTANCE

14 December 2026 · TEST ONLY · Production BLOCKED

## Portal ownership and observed traffic

Vite owns patient booking and report review, doctor orders and lab intake, QC and signing in this rehearsal. Entry components under `frontend-vite/src/pages` are `patient/PatientPortal.tsx`, `doctor/DoctorPortal.tsx` and `lab/LabPortal.tsx`. `frontend/e2e/lab002-browser.mjs` lives with the Playwright runner and actually opens those Vite routes. Next is a separate frontend with a separate listener. Its typecheck, lint, production build and HTTP response are distinct from browser acceptance.

| Surface | Method and result |
| --- | --- |
| Vite build | npm run typecheck, lint and build exited 0. The HTTPS smoke served the built bundle on 18443 |
| Next build | tsc --noEmit, lint and next build exited 0. Standalone test output used .next-bifix. Listener 18444 responded |
| Browser | The full browser path uses a strict ephemeral HTTP loopback Vite dev origin with a same-origin API proxy. In the integrated run this proxy validates the temporary Nginx TLS chain. Direct browser HTTPS rendering of every built asset has not been verified |
| Login | Role redirects, actual session cookies and form readiness observed. Browser request helpers read the CSRF cookie and attach X-CSRF-Token. Staff use the actual MFA endpoint and synthetic factors. The harness separately tests an unauthorized mutation |
| Clinical scope | Patient booking UI, reception, doctor order UI, browser signing, PDF inspection and consent checks run against disposable data. The initial unmodified local LAB-002 run passed all ten cases. See the E2E ledger for the integrated variants |
| API helpers | MFA enrollment, sharing grants, key enrollment, synthetic QC setup, handoff and negative authorization probes include Playwright request calls. Opening a browser does not make these UI actions |
| Limits | Notification UI and camera scanning need separate per-browser acceptance. Next clinical parity and full direct-origin HTTPS browser acceptance remain open. Staging does not serve unrestricted production APIs |

The API edge sets no-store. No live medical data or provider credentials were used. Readiness of a web server is recorded separately from the ability to navigate its pages.
