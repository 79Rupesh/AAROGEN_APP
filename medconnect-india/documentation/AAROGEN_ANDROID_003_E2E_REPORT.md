# AAROGEN ANDROID-003 Android end-to-end evidence

The real LAB-002 backend checks verified booking, price and slot checks, intake, sample collection, billing, named bench processing, synthetic governed QC, independent signer enrollment, pathologist-signed release, patient and doctor decryption and denial after consent revocation. The Android add-on uses a disposable signed report and an encrypted backup exported by the existing Vite keystore. No real patient data is used.

| Scenario | Evidence |
| --- | --- |
| Account | Existing native contracts and ANDROID-002 fixture suite. Mobile and email providers remain unverified in live operations. |
| Laboratory booking | PASSED on emulator-5554. The device called directory, catalog and the server's home quote. It reserved, retried the exact request, moved and cancelled the booking. It also retrieved its own history and sample collection notification. |
| Released report | PASSED on emulator-5554. The device rejected a wrong passphrase, imported the Vite-generated encrypted backup, decrypted the actual signed report, displayed a PDF page and cleared the owned PDF buffer on close. The test then locked the vault and confirmed the patient repository denied requests after sign-out. Independent Dart tests also verified the Python TEST ONLY envelope and rejected tampering. |
| Consent | LAB-002 browser revoked doctor access and confirmed subsequent server denial. Native grant forms and access history still require dedicated device acceptance against the main FastAPI service. |
| PHR and document security | Existing vault suite runs isolated scanner, storage and one-use grant checks. Android system picker and in-app download need dedicated device acceptance. |
| Physical Android device | Pending. |

The last combined suite returned exit 0 with 8 passes in 340.57 seconds. Reproduce from the repository root with the installed Flutter and local PostgreSQL. Set `AAROGEN_ANDROID003_EMULATOR=emulator-5554` and run `python -u backend-nest/test/run_parity.py --lab002`. The runner uses a temporary encrypted backup and an ADB reverse mapping on one ephemeral port and removes both after execution. The first attempt could not establish a session via the host alias. The second rendered the signed PDF and revealed a read-only buffer cleanup exception. The last run passed with the actual widget and buffer ownership fix.

