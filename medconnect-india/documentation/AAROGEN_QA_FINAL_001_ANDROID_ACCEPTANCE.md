# QA-FINAL-001 · Android

**PARTIAL · TEST ONLY.** Flutter client 0.10.6+18. An isolated API 30 x64 emulator (AAROGEN_TEST_ONLY_API30, emulator-5556) was empty before installing the test driver. No personal phone, real camera image, Android release installation or store delivery was authorized or used.

| Run | Result | Scope |
|---|---|---|
| pub, analyze, flutter | Offline lockfile and analysis succeeded, 85 tests passed, two skips | Host widget and logic tests. See the ledger for separate mobile API runs. |
| android, ANDROID006 | 32 and 11 passes | Account, delivery and notification contracts using isolated providers. |
| combo | Exit 0, 877 s | Native account setup and OTP, Android booking and synthetic payment recovery, Windows intake, web receipt, laboratory review, signed versions, independent doctor access, revocation and restore. The test uses ephemeral pinned HTTPS and multiple clients. A server assertion is not proof of each screen. |
| patientdevice | Exit 0, 460 s | Two Flutter integration invocations and their Python orchestrator. The system picker, upload, retrieval, consent approval, rejection and revocation, expired session, synthetic QR images, encrypted backup exchange, wrong passphrase and tamper refusal, doctor key proof and restart were exercised. The restarted app restored the session with the vault locked until unlock. |

The source harnesses are apps/android/integration_test/stage_device.dart and patient003_fix_test.dart, backend/tests/lab002_acceptance.py and android003_fix_acceptance.py. The latter forwards temporary loopback endpoints only to the test emulator. The tests use different profiles. Successful QR image decoding does not qualify physical scanning.

The first ephemeral driver expired. Its replacement was installed only after a package check. SHA-256 of the pinned driver was `6d86b797c970bc7fe31078bb42b7b0d96e55d7f7c560adc70909530c13cf0e31`. This debug driver contains test configuration and must not be distributed. The verified driver was removed before the picker run. The final temporary app digest matched the local QA build before removal. The empty package state was rechecked and that emulator was stopped. Existing RELEASE-001 APKs were preserved. There are no Android release source changes in this QA delta.

## Remaining work

Use an authorized physical-device matrix for biometrics, protected surfaces and screenshots, background and process death, camera, scanner permissions, TalkBack, Hindi text scaling, orientation, slow network, real delivery and update/reinstall. Complete remaining staff, correction, settings, patient and guardian cases per the matrix. Review data retention, consent expiry, display of unverifiable historical results and key recovery with independent owners. No screenshot evidence was collected.
