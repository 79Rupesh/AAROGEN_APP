# AAROGEN GATEWAY 002 E2E REPORT

13 December 2026 · TEST ONLY · Production BLOCKED

## V · Native and browser acceptance

The first installed 0.3.0 acceptance used a per-user NSIS installation, a loopback-only WebView2 test attachment, Playwright in Chromium, isolated FastAPI and disposable PostgreSQL. The app was launched by `backend/tests/desktop001_acceptance.py`. `frontend/e2e/desktop002.mjs` exercised the installed UI and `frontend/e2e/lab002-browser.mjs` exercised the authorized browser. This is the specific integration scenario, separate from the full LAB-002 suite.

```powershell
$env:PYTHONUNBUFFERED='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\install-g2\aarogen-desktop.exe'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

Exit 0, 1 passed and 9 deselected, 247.16 s. Windows logged in with MFA and exercised the TEST ONLY card, confirmation of a label, cancellation of a barcode proof, virtual invoice and receipt. The Technician loaded the approved policy, received the sample, encountered the expected duplicate denial and tested sample identification. After delivery, the installed worklist displayed SIMULATED hardware, APPROVED mapping, STAGED input and a SAMPLE_OR_ORDER quarantine. The Technician explicitly confirmed the staged observation and selected review with QC.

| Step | Evidence boundary |
| --- | --- |
| Book, check in, identify patient, create clinical order, collect, bill, assign and configure approved QC | Chromium and isolated fixture APIs. A separate 0.2.1 run also exercised branch, home intake and billing natively |
| Register existing branch-bound fixture serial, authorize machine and review test mapping | Staff API with owner password confirmation, current factors and distinct APPROVE identity in `backend/tests/gateway002_acceptance.py` |
| Enqueue, authenticate, synchronize, stage, duplicate, invalid sample | Real SQLite outbox, signed HTTP to FastAPI and signed response verification. A repeated source yields a duplicate. Unknown reference creates quarantine |
| Review | Actual installed Technician scope and existing QC-aware bench writer. Nothing was signed in Tauri |
| Verify and issue | Authorized browser workstation and independently enrolled key. V1 signed and encrypted. Patient verified PDF. Authorized Doctor read succeeded and consent revocation produced denial |
| Corrections | Browser V2 approval and signing. V1 ciphertext, digest and signature unchanged. V1 virtual report job rejected after supersession. Independent access to V2 required a new capsule |

## Combined mobile test

```powershell
$env:GRADLE_OPTS='-Dorg.gradle.workers.max=2 -Dorg.gradle.daemon=false -Dorg.gradle.parallel=false'
$env:FLUTTER_SUPPRESS_ANALYTICS='true'
$env:JAVA_TOOL_OPTIONS='-XX:ActiveProcessorCount=2'
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:AAROGEN_CLINICAL005_LIVE='1'
$env:AAROGEN_ANDROID006_LIVE='1'
$env:AAROGEN_ANDROID007_LIVE='1'
$env:PYTHONUNBUFFERED='1'
$env:AAROGEN_GATEWAY002_LIVE='1'
$env:AAROGEN_DESKTOP_TEST_EXE='D:\AarogenDev\install-g2\aarogen-desktop.exe'
$env:AAROGEN_CLINICAL005_BROWSER='1'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

The first combined attempt reached Technician review, then the transient user menu failed to expose the logout button before the UI timeout. Exit 1. The test now activates the visible Settings sign-out control and still checks the cleared UI and denial of the prior session. No application or server authorization change was made to fix automation.

### Combined rerun on 13 December 2026

Exit **0** in **535.98 s**, **1 passed, 9 deselected, 4 warnings**. Flutter reported **+1, All tests passed**. This was a coordinated case on migration 0029. The independent unfiltered LAB-002 suite passed 10/10. See [the regression report](AAROGEN_GATEWAY_002_TEST_REPORT.md).

- Installed Windows and the synthetic worker repeated the card, label, cancellation, invoice, receipt, protected delivery, signed HTTP, staged result, duplicate, quarantine and Technician checks. The desktop sign-out and session denial assertions passed.
- Android instrumentation on `AAROGEN_TEST_ONLY_API30` exercised MFA, wrong-branch refusal, identity lookup, check-in, replay handling, booking payment, collection, address access removal, handoff, staff roles, D7 confirmation, duplicate sample rejection, bound QC and review. The unattested Pathologist session was refused.
- For the released gateway booking, the Patient read the sample history and verified and opened the encrypted PDF. Android checked the Doctor grant, recipient signature and original digest. Tampering was rejected. The displayed PDF was cleared. The test rendered both V1 views and requested correction.
- The authorized browser held V1, reviewed and signed V2, and verified the unchanged V1 evidence. The queued V1 virtual print request failed after supersession. Android checked the superseded history, authorized Patient and Doctor V2 access, wrong-source denial and clearing. After patient revocation the Doctor session could no longer open the report. Both users logged out. See `apps/android/integration_test/doctor004_test.dart`, including the denial assertions after revocation.
- Observed verified PDF operations took 1072 ms and 801 ms, each using two requests. V1 viewer reopens took 975, 903 and 872 ms. The instrumented run counted 250 requests. These are single-run emulator observations, unsuitable as release performance thresholds.

The local test log `apps/android/.dart_tool/g2-androidLive2.log` is excluded from export. Disposable PostgreSQL stopped. The test device had no remaining reverse tunnel. The preserved FIX-02 debug APK was restored and verified by installed hash, then the emulator was stopped. Test Windows installations were removed. See [build evidence](AAROGEN_GATEWAY_002_BUILD_REPORT.md).

Only test profiles, synthetic records and a virtual print target were used. Human review, QC, consent, report versioning and workstation signing remained mandatory. This run cannot qualify a real analyzer, printer, scanner, Android phone, production network or clinical procedure.
