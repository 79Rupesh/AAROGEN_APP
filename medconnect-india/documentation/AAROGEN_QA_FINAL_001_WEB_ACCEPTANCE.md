# QA-FINAL-001 · Web acceptance

**PARTIAL · local Chromium and synthetic fixtures.** The R3 packages and Next archive are listed with SHA-256 in the closure report. The TEST ONLY Vite PHR build uses a sandbox projection. The standard build keeps it disabled. No production API, external scanner, key service or patient account participated.

## Next.js 0.1.0

- The offline build, ESLint, TypeScript and five keystore tests passed. An isolated Chromium context used an allowlist for the loopback origin, blocked service workers and exercised the standalone build through Nginx. The automated browser used the ephemeral test certificate exception only within the harness. A separate Python TLS client checked the test CA and edge behavior.
- All 124 App Router entries returned content at 1280 × 780. In the recorded entry pass 113 redirected and 115 showed a password field. These anonymous responses prove entry behavior only. Do not count a protected page as authenticated because the shell returned 200.
- Registration QF11 had three unlabeled inputs in the initial scan. Five controls now have associated labels. Focus and selection of OTP mode were exercised. No production OTP was sent.

## React and Vite 0.1.0

- 88 passing tests on vfull4, including the retained upload filename assertion. TypeScript app configuration and lint passed. The standard and sandbox builds were generated separately. Test-only providers and local credentials are excluded from both static packages.
- The 375 × 772 packaged browser run covered the landing page, registration, sign-in and eleven patient destinations with no application exceptions or observed asset failures on the successful run. It checked keyboard wrap and focus restoration, Back, unavailable navigation, role guards, the offline report error, reconnect, logout and stale session. Focus checks are not a screen-reader assessment.
- Five protected reads originally failed in the mounted TEST ONLY environment. Their existing handlers now respond for the owner. The browser checked denial before login and after logout and no-store response headers. Timeline responses use the expected patient identity and envelope. Missing verification and dates no longer manufacture a verified state or current date in the corrected Vite displays.
- The authenticated browser sent a synthetic PDF to the isolated vault, required an unverified receipt, reloaded the list, used the viewer button and checked one grant-bearing retrieval. The PDF matched byte for byte, the dialog closed and a request without a grant returned 403. The test service used a process-local key service, storage and scanner fixture. No visual PDF fidelity or external malware scanning claim follows. QF16 also covers failed upload retry, request keys, viewer MIME checks and cleanup in component tests.
- The admin2 browser exercised restricted administrative decisions. The lab, operations and combo tests used separate development profiles and sessions for desk, review, finance, order and amendment workflows. The roles2 run checked ten authenticated doctor routes, a clinical administration heading for the administrator and a denial for the technician. Two quality actors each received 403 on the two unscoped protected reads. On the correct site, DRAFT could read bindings and APPROVE could read decisions. The inverse requests required 403. The roles2 assertions ran on the lab002 development profile. The R3 lab archive is a separate build from the same source.

## Evidence and limitations

Use frontend/e2e/qa-final001.mjs, release001-smoke.mjs, lab002-browser.mjs, backend/tests/release001_web.py and frontend-vite/src/test/qaFinal001.test.tsx and qaFinalPhr.test.tsx. Screen status reflects the narrowest defensible evidence. A component assertion alone does not mark an installed or authenticated screen as executed. Verify every protected Next workflow and all role and consent permutations. Repeat with physical keyboards, screen readers, text scaling, Hindi and English, slow or interrupted network, long translation strings and remaining dialogs. No screenshots were collected.
