# ANDROID-007 | Eight-workspace acceptance

**VERIFIED WITH LIMITATIONS** for the tested instrumented flow. API 30 x86_64. Automated taps and screen assertions in apps/android/integration_test/doctor004_test.dart and lab005_live.dart ran in the installed Flutter integration build. Login and many transactions use session and repository methods. The dynamic fixture supplied only synthetic accounts. No manual human walkthrough. No physical-device claim.

| Workspace | Automated Flutter screen evidence | Additional evidence and remaining boundary |
|---|---|---|
| Patient | Dashboard and Health Card action, Book tests tab, Medical records and Doctor records, document filter and event open, prescription viewer and report viewer | Booking creation through Chromium. Native booking history, sample data, consent and encrypted report access via repository. No optical Health Card scan. |
| Doctor | Verified doctor, authorized Patients list, selected patient and Consultations & drafts, verified report | Login and MFA, wrong role denial, consultation draft and finalize, signed prescription, appointment, catalog, idempotent order and consent checks via repository. |
| Laboratory Owner | Selected owner grant and reached Branch overview | Owner operations, dispatch and explicit branch permission checks. Staff, catalog and management actions have partial UI coverage. |
| Branch Admin | Explicit admin grant in same test login and Branch overview | Scoped statistics and operations, admin-only unpaid void widget visibility. No broad cross-branch admin. |
| Receptionist | Selected site and reached Booking desk | Health ID, wrong branch denial, check-in, replay, order, invoice and recorded synthetic cash through client. Widget check-in tests also submit the form. |
| Phlebotomist | Assigned home visits | Assigned visit, collection, handoff and loss of address access via repository. |
| Technician | Assigned samples and QC widget checks | Receipt, duplicate denial, bound QC, technical review and version-bound correction request via repository. Synthetic controls only. |
| Pathologist | Assigned reviews and quality status | Assigned case and denial of unattested action, no mobile sign-and-release control. Only authorized browser workstation performed signing. |

All six laboratory widget cases in test/lab005_test.dart exercise grant loss. The owner and admin are distinct grants in one synthetic account. Direct API tests cannot establish usability of every form. Clinical browser automation covers the workstation steps in frontend/e2e/lab002-browser.mjs. Full human traversal of all actions, data-entry error recovery, contrast, touch target sizes and TalkBack are still open.

## Clinical integrity

The optimized --lab002 chromium case passed after an isolated V1 release. The Android apps verified both recipients and rendered the first report. Wrong key binding, altered ciphertext, incorrect signature, revoked signer, version and order changes were rejected. A technician requested correction. The workstation revalidated, reviewed, signed and issued V2. Browser assertions compared V1 ciphertext, SHA-256 and signature unchanged and required separate access for the new doctor capsule. The client rendered the corrected version and checked superseded history. Consent revocation, access denial and both logouts passed. A separate CLINICAL-005 suite verifies withdrawal, identity incident and HTTP 410 for stale resources. No mobile lab release, payment or diagnosis was enabled.

## Layout, camera and accessibility

The widget suite covered scaled narrow Hindi notifications and offline retry, small large-text login, Hindi consent and doctor labels, English/Hindi report states and PDF viewports 274 × 439, 640 × 274 and 900 × 1050. The actual emulator is 1080 × 1920. Widget dimensions are logical test viewports. Android API 24 minimum, other Android versions and ARM64 still need device runs.

The scanner accepts the supported Health Card contract, rejects extra fields, unsupported versions, arbitrary URLs and invalid sample paths. It closes on protected lifecycle changes. Three parser repetitions and sample validation were exercised. There is no expiry field in this card format. Server resolution and current authorization remain necessary. Optical scan quality, physical permission prompts and background during a real scan remain open. See TEST_REPORT for the separate emulator permission checks.
