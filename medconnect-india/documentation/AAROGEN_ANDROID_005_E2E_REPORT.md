# ANDROID-005 | Isolated acceptance | 12 December 2026

AAROGEN_TEST_ONLY_API30 on emulator-5556, FastAPI, Vite in LAB-002 mode, Chromium and PostgreSQL 18. The lab002 parity runner creates a disposable migrated database. Fixture seeding and independent workstation attestation have separate authority from restricted HTTP requests. Device traffic uses ADB reverse and loopback. The test fixture travels through a temporary, package-private file with cleanup. All people, observations, signatures and policies are TEST ONLY.

## Acceptance register

| Stage | Verdict | Direct evidence and scope |
| --- | --- | --- |
| Prior CLINICAL-004 binary checksum, signature, installation and launch | EXECUTED AND PASSED | Exact version, hash and timings in [audit](AAROGEN_ANDROID_005_AUDIT.md) |
| Prior binary clinical UI | EXECUTED AND FAILED | App configuration unavailable after launch. The prior binary was preserved. The new build supplies local origins |
| CLINICAL-004 on updated Android source | EXECUTED AND PASSED | doctor004_test.dart and lab005_live.dart. Doctor and patient login, MFA, denied patient access to doctor endpoint, dashboard, patient selection and consultation form. Draft creation, update, version-2 reopen, finalization, Ed25519 enrollment proof, issue, doctor PDF verification, negative digest, patient PDF open and close, availability and appointment. Writes use the native repositories |
| Owner | EXECUTED AND PASSED | Device login, factor challenge, authorized branches, staff, catalog, published analytics response, denied case and password confirmation. Server test also denies a second laboratory. No proof of published volume when the response is unpublished |
| Branch admin | EXECUTED AND PASSED | Same synthetic manager with distinct branch grant. Native PROCESS task dispatch and destination acceptance. HTTP tests separately check zero-paid void and replay |
| Reception | EXECUTED AND PASSED | Android rendered authorized branch selection and booking desk. Native code validated synthetic Health QR data, resolved identity, denied wrong branch, converted a booking twice to one order, checked invoice association, confirmed collection and recorded cash |
| Home collection | EXECUTED AND PASSED | Android signed in as assigned collector, loaded visit, opened permitted address, rejected another booking address, confirmed collection and handoff, then denied address access. Only the synthetic visit was moved into the active time window |
| Technician | EXECUTED AND PASSED | Device received the dispatched sample, confirmed order linkage, rejected duplicate receipt, read the active synthetic policy, recorded a branch-bound QC observation, entered an analyzer-associated value and reviewed it. Refetch confirmed the state change. Clinical case read was denied |
| Pathologist on Android | EXECUTED AND PASSED | Fresh professional session displayed scheduling metadata in the API response. No workstation-authorized case was returned. Direct case read was denied. Widget test independently checks the restricted visual state |
| Laboratory signing from Android | BLOCKED | Explicit workstation and on-site requirement. No mobile release action |
| Authorized laboratory report | EXECUTED AND PASSED | frontend/e2e/lab002-browser.mjs exercised named work, QC, technical review, separate laboratory keys, PDF preparation and workstation release. Desktop authority was provisioned only for the matching session |
| Same report on Android patient | EXECUTED AND PASSED | Matched released booking, order and sample state, unlocked the patient vault using its browser-created encrypted backup, checked report digest, decrypted, rendered and checked cleared bytes |
| Same report on Android doctor | EXECUTED AND PASSED | Grant approval, separate recipient material, original digest, invalid vault and tamper denials, PDF rendering and cleanup. Patient revoked consent. Further reads and clinical writes denied. Both sessions logged out |
| Cross-tenant, cross-branch, suspended and revoked access | EXECUTED AND PASSED | test_android005_staff_boundaries and LAB-002 security cases with independent labs, two sites, denied role and factor, revoked assignment, disabled account and audit check |
| All operational forms by human touch, real camera, printer, device integrity and analyzer | NOT EXECUTED | Repository integration and widget coverage do not establish physical performance |
| Real devices and provider delivery | NOT EXECUTED | No authorized physical target was identified. No live infrastructure was used |

The browser creates the signed report. Patient and doctor open that same report by ID and digest on Android. A separate reservation supports the Android branch intake and bench mutations. A third supports field collection. This is not evidence of a single Android-authored order going through every clinical screen. Mobile role changes are tested with synthetic sessions. The device integration uses an in-memory session token store, platform vault and the actual HTTP client. The separately installed debug binary is tested through UI automation.

## Reproduction

Use a configured test AVD and local toolchains. From medconnect-india run the commands below with a disposable PostgreSQL installation available to the parity harness. Exclude any live credentials. The device test replaces the installed test app. Run the packaged check only after installing the verified debug binary.

```powershell
$env:AAROGEN_ANDROID005_EMULATOR='emulator-5556'
$env:PYTEST_ADDOPTS='-s -k chromium'
python -u backend-nest/test/run_parity.py --lab002
```

The successful run in android005-live3.log exited 0. Pytest selected one composite test with nine deselected. Flutter reported one successful device test. Browser and Android phases are contained in that test. The two earlier attempts are described in the test report.


## Standalone installed application

EXECUTED AND PASSED. After building and verifying the standalone debug APK, the same harness was run with AAROGEN_ANDROID005_INSTALLED=1. backend/tests/android004_apk.py in staff mode first matched the installed SHA-256. UI Automator then performed login, staff workspace selection, MFA, assigned branch selection, booking desk and scan control visibility and logout. The adb launch wait timed out on this emulator. Android subsequently displayed the application and the UI assertions passed. See [installed evidence](AAROGEN_ANDROID_005_APK_BUILD.md) for the two measured starts.
