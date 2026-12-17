# ANDROID-006 | End-to-end acceptance

Only TEST ONLY synthetic accounts, isolated FastAPI/PostgreSQL and the AAROGEN_TEST_ONLY_API30 emulator were used. Provider data did not leave the harness.

| Scenario | Evidence and observed scope |
|---|---|
| A. Booking | A synthetic confirmed booking generated durable scoped rows. The Patient flow read booking-category items, marked one confirmed booking read via POST, then read the page again and verified the same ID on the server. The Patient notification screen was mounted through InboxButton. |
| B. Versions | The real REPORT_RELEASED and REPORT_CORRECTED notices appeared in Documents. Each tap resolved to the expected order. The test then followed authorized report history and verified and cleared the PDF. The browser workstation signed V2 following a native correction request. V1 stayed in superseded history. Android checked digest, signing recipient, incorrect source denial and the Doctor view. |
| C. Consent | HTTP request from a verified Doctor after intake, Patient pending notice, approval and revocation signals. CLINICAL-005 rechecked the old Doctor notification after revocation and received 404. Revoked access did not return a protected document. |
| D. Device ownership | Two synthetic registrations for one account, refresh, conflicting owner denied, logout, old bearer 401, bound records removed, second user registration and removal. A separate account probe saw an empty inbox and 404 for the first user's ID. No real push token. |
| E. Reminders | Two timezone-aware availability slots. Patient confirmed, rescheduled and cancelled. Both reminder rows closed. The Patient and Doctor saw three valid lifecycle kinds without stale reminders. A cancelled lab booking also closed its reminder. |
| F. Resilience | Flutter fake network, account, method-channel and lifecycle tests exercised unavailable API, cancelled retry, no write replay, expired session, malformed links, lock cancellation, inactivity, resume and logout. Android integration tested native capability checks. Hardware transitions and carrier/network switching remain unverified. |

## Reproduction

Use a fresh test shell from medconnect-india with Flutter and Android SDK on PATH, PG_BINDIR configured and the test device booted. The runner makes a private short-lived fixture and build defines, starts synthetic services and removes temporary tunnels.

```powershell
$device='emulator-5556'
$env:AAROGEN_ANDROID005_EMULATOR=$device
$env:PYTEST_ADDOPTS='-s -k chromium'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
python -u backend-nest/test/run_parity.py --lab002
```

This selects the Chromium booking-to-signature scenario and the Android integration target `integration_test/doctor004_test.dart`, which imports `lab005_live.dart`. The first run reached booking read-back but did not find the report card in the unfiltered list. The second reached the report callback but ran an assertion during a guarded Flutter pump. The revised test waits for the first authorized page, selects Documents, independently checks the server event, taps the matching card and asserts route and order after navigation. The final live3 run passed one selected case in 208.33 seconds, nine deselected. The Flutter target reported one pass in 63 seconds. Staff login, MFA, wrong-branch denial, booking desk, home collection, handoff, post-handoff address denial and both logouts passed. This integration target preceded the final settings and version decoding fixes. The packaged application is checked separately.

## Performance sample

First authorized page renders took 545 and 377 ms. The release and corrected card checks took 2720 and 2696 ms including deliberate test pumps, the filter and extra assertion. The booking GET, POST, GET sequence with native probes took 231 and 115 ms. Four synthetic SMS retry passes, including fixture database queries, took 38.3 ms wall time. Python process CPU measured 0.0 ms at the host timer resolution. This excludes PostgreSQL CPU and idle service memory. No sustained worker load profile was performed.

The badge requests one item for the current workspace. The center issues a page GET on open, one GET per filter or page change and a mark POST plus GET for read-state refresh. Open uses one POST and the selected workspace refreshes its own authorized data. The harness adds independent read-back and event assertions. There is no background poll of all eight inboxes. Session and policy can revalidate on resume. Single debug observations include test overhead. See the APK build record for installed startup and memory measurements.
