# LAB-002 closure browser acceptance

Run `python -u test/run_parity.py --lab002` from `backend-nest` with the PostgreSQL 18 binary directory in `PG_BINDIR`. The test named `test_chromium_booking_to_signed_report` starts the isolated FastAPI service and Vite lab002 mode and opens independent browser sessions. Real requests use PostgreSQL RLS with `medconnect_app_user`. The fixture provisions synthetic patients, credential and workstation evidence, branch authority, test catalog, lots and an approved doctor consent. Configuration requests, scheduling, clinical orders, QC review, signing, encryption and consent revocation exercise their application endpoints.

| Brief stages | Evidence asserted |
| --- | --- |
| 1–4 | Verified sandbox lab and branch, configured catalog and actual available slots through the booking API |
| 5–7 | Branch analyzer binding, TEST ONLY draft, independent approval and activation |
| 8–11 | Patient sign-in, permanent 14-digit card, branch/test/slot selection and persisted booking |
| 12–16 | Reception sign-in, Health ID check-in, actual clinical order, sample collection, invoice and payment. Duplicate check-in is separately tested by concurrent API requests. |
| 17–20 | Technician sign-in, receipt, observation and analyzer association, real branch QC run and review |
| 21–24 | Named pathologist assignment, local encrypted signing key, independent enrollment, verification, actual PDF preview and Ed25519 signature |
| 25–26 | Server seals the exact verified PDF bytes and commits release |
| 27–32 | Patient history, report selection, wrong-passphrase denial, unlock, signature and digest verification and real decrypted PDF display |
| 33–35 | Consent-bound doctor X25519 capsule, browser decryption with matching PDF digest, revocation and denied retrieval |
| 36–38 | Different patient, employee of another laboratory and unauthorized branch denied |
| Doctor ordering | A verified doctor places a separate clinical order and sees its pending status |
| Home custody | The HTTP/PostgreSQL suite covers an assigned field visit through receipt. Real field operations are outside this synthetic run. |

### Required stage outcomes

| Stage | Outcome | Verification |
| --- | --- | --- |
| 1. Verified lab | Executed and passed | Independent synthetic lab eligibility evidence |
| 2. Eligible branch | Executed and passed | Active verified branch and configuration API |
| 3. Test availability | Executed and passed | Existing catalog plus branch offer |
| 4. Slot availability | Executed and passed | Real availability response through PostgreSQL |
| 5. Analyzer binding | Executed and passed | Authorized binding request |
| 6. QC policy draft | Executed and passed | TEST ONLY scope and supplied criteria |
| 7. Independent approval | Executed and passed | Different users submit and approve before activation |
| 8. Patient session | Executed and passed | Browser login and permanent Health ID |
| 9. Branch selection | Executed and passed | Directory and branch picker |
| 10. Test and slot selection | Executed and passed | Test selected from the actual branch catalog |
| 11. Booking | Executed and passed | Persisted booking reference |
| 12. Reception lookup | Executed and passed | Scoped desk search |
| 13. Identity check | Executed and passed | Permanent Health ID submitted at check-in |
| 14. Clinical order | Executed and passed | Browser sees its identifier. API test submits simultaneous retries and verifies one order and sample. |
| 15. Payment | Executed and passed | Invoice and recorded cash payment |
| 16. Collection | Executed and passed | Actual sample enters collected state |
| 17. Receipt | Executed and passed | Assigned technician receives the actual barcode |
| 18. Result entry | Executed and passed | Synthetic value and branch analyzer accepted |
| 19. QC | Executed and passed | Technician records TEST ONLY control and the backend evaluates required evidence |
| 20. Technician review | Executed and passed | Approved branch policy gates transition |
| 21. Assigned pathologist case | Executed and passed | Workstation evidence and named handoff |
| 22. Verification | Executed and passed | Clinical results verified after technician review |
| 23. PDF | Executed and passed | Previewed actual verified PDF |
| 24. Signature | Executed and passed | Independently registered Ed25519 key signs the verified report |
| 25. Encryption | Executed and passed | X25519 capsule and AES-GCM envelope retrieved |
| 26. Release | Executed and passed | API confirms final report |
| 27. Patient history | Executed and passed | Reloads the report history from the API |
| 28. Released report selection | Executed and passed | Report viewer opens the released envelope |
| 29. Keystore unlock | Executed and passed | Wrong passphrase denied. Correct passphrase unlocks. |
| 30. Decryption | Executed and passed | Browser obtains PDF bytes after authenticated decryption |
| 31. Signature and integrity | Executed and passed | Ed25519 verification and matching SHA-256 digest |
| 32. PDF display | Executed and passed | Browser renders a PDF iframe and confirms its bytes |
| 33. Consented doctor | Executed and passed | Doctor proves X25519 ownership and decrypts matching PDF |
| 34. Revocation | Executed and passed | Patient revokes the actual grant |
| 35. Doctor denied | Executed and passed | Capsule retrieval denied after revocation |
| 36. Other patient denied | Executed and passed | Separate patient browser context receives 404 |
| 37. Other laboratory denied | Executed and passed | Separate laboratory technician receives denial |
| 38. Unauthorized branch denied | Executed and passed | Pathologist cannot open the case through the other branch |

Home custody executed and passed in the API suite using simulated field events.

All requests use loopback services. Chromium has only client configuration and synthetic account credentials. The independent fixture issues a TEST ONLY workstation attestation for the newly authenticated pathologist session. [Regression results](AAROGEN_LAB_002_FINAL_TEST_REPORT.md)
