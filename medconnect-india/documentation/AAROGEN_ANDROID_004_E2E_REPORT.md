# ANDROID-004 | Full-stack acceptance

**Doctor workflow verified with limitations on emulator-5556, API 30, using synthetic accounts.** The final isolated run of the nine LAB-002 cases exited 0 in 501.30 seconds. Its Flutter integration test passed in 1 minute 46 seconds. The browser, Flutter integration target and packaged application have separate evidence.

Run from medconnect-india on a provisioned test machine. Set PG_BINDIR to PostgreSQL 18 bin and JAVA_HOME to the Android Studio JBR. Start the existing AAROGEN_TEST_ONLY_API30 emulator. The commands below assume the assigned emulator serial is emulator-5556.

```powershell
$env:AAROGEN_ANDROID004_EMULATOR='emulator-5556'
$env:PYTEST_ADDOPTS='-s'
python -u backend-nest/test/run_parity.py --lab002
```

The restricted app user runs the real handlers. The test migrator and fixture issuer stay separate. The browser and Android receive no database credentials. Device inputs are synthetic and go through a short-lived private mailbox. Test-only LAB-002 quality policies are confined to the disposable database.

| Scenario | Observed result |
| --- | --- |
| A • Authentication | A verified synthetic doctor logged in. The API denied the initial profile request without step-up, and denied an ordinary patient's doctor request. The device verified a single-use recovery code from real TOTP enrollment. The native workspace rendered the verified dashboard and patient list. The restricted backend test independently denied a second unverified session, reused recovery code, revoked login, suspended account and unverified clinical access. |
| B • Consent | The historical browser fixture grant was revoked. A fresh Health ID request remained pending until the patient approved it. The browser exercised patient-controlled sharing. The native doctor created another scoped request through the API. The authenticated patient granted report-only access, which could not authorize a clinical write. The server rejected self-approval and cross-patient approval. Revocation and expiry excluded stale grants. Audit records for the patient decisions and doctor actions were checked. |
| C • Consultation | The native repository submitted manual TEST ONLY content. The service persisted it with doctor attribution and returned it in the patient's history. Duplicate submissions returned one ID. Concurrent requests also produced one record. Changed content with the same operation ID returned 409. Direct PUT returned 405. No signed prescription or draft lifecycle was exercised. |
| D • Laboratory order | Android fetched an eligible laboratory branch and real synthetic catalog, selected a test, submitted the clinical indication and observed the resulting reference in branch and consent history. A retry returned the same order ID. The backend additionally checked concurrent duplicate suppression and denied a patient acting as a doctor. A separate pending doctor-order inbox for patients remains unsupported. |
| E • Encrypted report | Chromium completed the laboratory booking, intake, payment, assigned bench, TEST ONLY QC, independent signing, encrypted release and patient PDF decryption. A patient-side browser operation rewrapped the actual document key for the doctor. Android imported the browser envelope, unlocked, exported, locked and reimported it. The untouched bundle passed recipient, version, authenticated decryption, Ed25519, SHA-256 and PDF checks before negative cases. Android rendered the verified page and cleared document bytes on close. After patient revocation the same capsule and clinical submission were denied. |
| F • Security | The device rejected a wrong passphrase, changed recipient key ID, invalid signature, corrupted ciphertext, revoked signer, invalid version and wrong order. A unit test checked key mismatch and cross-account import. The server enforced consent ownership, clinical scope and session revocation. Logout invalidated the repository. |

## Evidence boundaries

The doctor integration entry is apps/android/integration_test/doctor004_test.dart. It exercises the real widget dashboard and patient navigation. Clinical submissions, consent actions, recovery-code verification, vault calls and denial cases run through the app services. The patient decision uses a separately authenticated patient session. The submitted order and the pre-existing released laboratory report are separate records. No synthetic response substitutes for report signing or decryption.

Relevant sources include backend/tests/lab002_acceptance.py, backend/tests/lab002_browser.py, frontend/e2e/lab002-browser.mjs, apps/android/integration_test/lab002_fixture.dart and apps/android/test/doctor004_test.dart. The durable summary is recorded here. Local run details remain under apps/android/.dart_tool/android004-doctorfinal.log.

Earlier debug attempts stalled during initial rendering and one interrupted run had no result. The software emulator reported an Impeller shader error. The debug manifest now selects the compatible renderer. A subsequent local transport failure occurred after vault validation. Development HTTP calls use fresh connections. The next attempt verified the PDF but exposed a 90 pixel overflow on a short display. The shared PrivatePdf layout now reserves page-control space. The successful rerun included the same cryptographic checks and original consent gates. Small portrait, landscape and tablet-sized viewer layout tests also passed. Real hardware, live providers and production release remain unverified.


## Patient and Doctor key lifecycle regression

The full --android003-fix run on the same API 30 emulator passed. The app exercised system file selection, PHR upload and download, ownership isolation, camera denial, patient consent, expired session recovery, first enrollment and lost-response recovery. The verified Doctor then completed first key publication with proof of possession, encrypted export, lock and re-import. A second create-only enrollment was refused. Chromium opened the Android-exported patient backup. After a force stop and a second app launch the patient session and encrypted backup import worked. This is separate from the Chromium-to-Android Doctor backup and signed report case above.

These cases use Flutter integration entrypoints on a real emulator against disposable services. Only the package-specific section below describes evidence gathered directly from the preserved debug APK.


## Installed APK | VERIFIED WITH LIMITATIONS

The preserved 0.4.0+5 debug APK was installed on emulator-5556. The host and installed base.apk SHA-256 values matched before and after the test. The driver in backend/tests/android004_apk.py used Android's accessible controls and a synthetic verified Doctor. Login, a real step-up challenge, a single-use recovery code from the test factor, the verified dashboard, the authorized patient screen with search field and logout back to sign-in all passed. The backend and database were disposable. The test server stopped and the two temporary ADB reverse ports were removed.

This run used the standard APK entrypoint. The Flutter integration entrypoints separately exercised the API, native vault, consent changes, clinical entry, order and report cryptography. The browser fixture completed the laboratory signing and release. The installed-build check covers the specified navigation and authentication subset only. There was no manual device review. Android's launch wait timed out before display. [Startup measurements and checksum](AAROGEN_ANDROID_004_APK_BUILD.md) remain part of the verdict.
