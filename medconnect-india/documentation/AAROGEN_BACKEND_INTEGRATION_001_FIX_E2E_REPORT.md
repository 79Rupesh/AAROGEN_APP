# AAROGEN BACKEND INTEGRATION 001 FIX E2E REPORT

15 December 2026 · TEST ONLY · Production BLOCKED

## Scenario and evidence

The table records observed actions and clearly marks the coordinated device portions. The isolated browser baseline completed 10 tests. The HTTPS4 and HTTPS6 runs completed the web, native and gateway actions through V2 before failing the independent replay comparison. These observations are useful even when a later stage of the suite fails.

| Requested step | Surface | Observed action or limit |
| --- | --- | --- |
| 1–2 Patient login and reservation | Vite and Android | Actual browser login, search, date and time, confirmation and single booking passed. On 15 December AuthScreen and BookingScreen passed on the Android emulator with pinned HTTPS, the real client and an in-memory test session store |
| 3–4 Match reservation and check in | Windows and Vite | Vite reception retrieved the reference and checked in the patient, returning an order. The coordinated test found one extra booking for this patient, lab and branch. The installed Windows client selected its exact reference and completed check-in. Patient web history independently confirmed that booking and order |
| 5–6 Invoice and payment | Reception UI | Vite server invoice and PAID status checked with a synthetic payment. Windows also displayed PAID on the Android reservation after invoice creation and synthetic payment. Virtual printing was exercised separately |
| 7 Collection and handoff | Reception UI and browser API | Windows collected the Android reservation with its scanned sample reference. Processing and verifying assignments use authorized requests and acceptance with separate workers |
| 8 Receipt | Installed Windows UI | Technician receipt, rejected duplicate receipt, invalid barcode and duplicate scan handling |
| 9–10 Ingestion and association | Python gateway, API, Windows | Scoped registration and independent mapping approval, encrypted local queue, signed observation, acknowledgement, duplicate and wrong-sample quarantine. Windows selected the staged result for the assigned sample. Both ASTM and HL7 were independently tested in the gateway suite. The HTTPS feed uses ASTM |
| 11–12 Technical review and QC | Windows and API | Active policy list and review controls exercised. The test issuer provisions synthetic authorities, lot and session evidence. No patient-use QC values or real analyzers |
| 13–14 Workstation and encrypted release | Chromium pathologist UI | Separate enrollment approval, current session, preview and signing. Synthetic attestation for one browser login. Wrong role and wrong branch refused. Patient decrypted the PDF after a rejected passphrase. The digest matched |
| 15 Persistent notification | Database and notification tests | Persistent inbox present in the backup check. Retry, lease, rollback, recipient and scope checks have a separate suite. No live delivery |
| 16–17 Patient and doctor verification | Web viewer and authenticated browser API | Patient PDF and doctor capsule decrypted. Hashes compared independently. Mobile evidence is recorded separately |
| 18 Correction | Browser or coordinated Android request | Browser technician requested correction after V1 in the desktop-only rehearsal. The synchronized run observed an Android request after both V1 PDFs were rendered |
| 19 Independent V2 | Browser | Workstation reconfirmation, acceptance, separate technician proposal, QC review, new PDF and signature. Native pathologist signing remains disabled |
| 20–21 V1 and obsolete print | Browser API | Digest, signature and ciphertext unchanged. V2 linked to V1. Pending virtual V1 print submission failed after V2 |
| 22–23 Consent and denial | Browser API | The original grant was revoked and doctor access returned 403. A fresh grant and independent capsule were required. That probe runs before correction. Android observed access denial following revocation after review |
| 24 Different laboratory | Browser API | Outside technician denied case and report. Other patient and receptionist denied the encrypted bundle |
| 25 Audit | PostgreSQL | Tenant-specific audit assertions and row comparisons. No claim of manual inspection of every event |
| 26 Logout | Windows and mobile tests | Windows sign-out cleared protected work and denied the current-session IPC operation. Playwright closed browser contexts. Both Android test sessions logged out and the doctor repository lost authorization |

## Traceability

`backend/tests/lab002_browser.py` coordinates `frontend/e2e/lab002-browser.mjs`, `frontend/e2e/desktop002.mjs`, `backend/tests/gateway002_acceptance.py`, `apps/android/integration_test/integration_booking_test.dart`, `doctor004_test.dart` and `lab005_live.dart`. The web UI is served by loopback Vite development mode. Its API proxy and the Windows, gateway and emulator clients target the same trusted Nginx origin on 18443. Browser graphics, production mobile secure storage and production signing credentials are outside the scope of this synthetic harness.

## Coordinated run on 15 December

The emulator booted in 55.821 seconds. Installed package bytes matched the disposable build. The patient reservation phase passed before the first Windows session. Another app process ran the Android staff, doctor and review checks after the browser released V1. The logs recorded 250 measured requests during this second process. They include test setup, denials, polling and repeat opens. These are local samples, not production latencies.

| Observed Android exercise | Evidence and boundary |
| --- | --- |
| Staff | Login, step-up, wrong branch and health ID assertions. Reception, phlebotomist, lab admin, branch admin, technician and pathologist widgets rendered. Additional staff work uses separate synthetic appointments |
| Doctor | MFA, verified dashboard, authorized patient and consultation form in the UI. Repository and API tests covered grant state, prohibited writes, draft recovery, finalization, signing proof, patient prescription and appointment. The patient prescription PDF opened and closed |
| V1 | RELEASED notice persisted. Document filter and inbox rendered. Android verified the same booking, patient PDF and doctor recipient digest. The patient PDF probe measured 2185 ms and three repeat opens measured 2411, 2480 and 2312 ms. Tamper checks and PDF clearing passed |
| V2 | The Android client submitted the correction request. The browser signed the independent version, retained V1 and rejected the old virtual print. Android displayed REPORT_CORRECTED, checked supersession, verified both recipients and rejected an incorrect source. The V2 patient PDF probe measured 1221 ms |
| Revocation | Android revoked the grant and attempted another open and a clinical write. Both failed. The patient list was empty and both sessions logged out |

The patient sign-in and booking screens, staff dashboards, doctor controls, inbox and PDF rendering are Android widget evidence. Calls made directly through secure repositories, including grant mutation, do not establish a complete manual touch path. Virtual printing, synthetic worker delivery and browser test attestation do not establish acceptance of physical devices, real dispatch or a production workstation.
