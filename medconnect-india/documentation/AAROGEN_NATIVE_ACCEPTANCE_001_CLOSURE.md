# AAROGEN NATIVE-ACCEPTANCE-001 closure

20 December 2026 · TEST ONLY · Overall PARTIAL · Production BLOCKED

FastAPI remains authoritative. All connected runs used synthetic identities, isolated PostgreSQL 18.4, fake monetary events, local gateway software and virtual printing. No clinical default, external delivery, payment processor, production signature, public deployment or physical equipment was enabled. The web and native applications have different coverage.

| # | Area | Verdict | Evidence and remaining work |
|---:|---|---|---|
| 1 | CORE-INTEGRITY prerequisite | VERIFIED WITH LIMITATIONS | Seven focused tests, 62 current-head integration passes and the account-switch regression. Reviewed 0034 functions, lock and replay behavior. Live Redis was unavailable. |
| 2 | Android patient workspace | PARTIAL | Installed registration, OTP, recovery, refreshed session, booking and checkout. Separate picker, PHR, consent, prescription PDF, browser backup and restart passed. Rescheduling, profile and settings coverage is incomplete. |
| 3 | Android doctor workspace | PARTIAL | MFA, authorized patient selection, consultation, prescription, appointment and V2 viewing passed with mixed UI and repository coverage. |
| 4 | Android laboratory owner workspace | PARTIAL | Authenticated branch selection, catalogue, staff read and statistics checks. Staff changes and the entire inventory UI remain unverified. |
| 5 | Android branch admin workspace | PARTIAL | Explicit branch assignment, dispatch, handoff and scope checks. End-to-end Android refund review and every administrative panel remain open. |
| 6 | Android receptionist workspace | PARTIAL | Real desk rendered. Health ID, wrong branch, check-in replay, invoice and manual payment also exercised through the repository. |
| 7 | Android phlebotomist workspace | PARTIAL | Assigned visit, collection, handoff and later address denial. Full control-by-control exercise remains open. |
| 8 | Android technician workspace | PARTIAL | Sample receipt, duplicate refusal, bound QC, review and role checks. UI coverage of invalid results, correction and consumption is incomplete. |
| 9 | Android pathologist workspace | PARTIAL | Task visibility and denial on unattested mobile session. No mobile signing. Full history interaction remains open. |
| 10 | Windows six-role acceptance | VERIFIED WITH LIMITATIONS | Installed 0.4.6 passed six46 across all six workspaces and idle46b across role changes. Prior 0.4.4 and 0.4.5 evidence retained. Signing remained on the authorized browser workstation. |
| 11 | Android financial acceptance | VERIFIED WITH LIMITATIONS | Android UI failure, double tap, restart after PENDING, capture reply loss and Retry, single payment, receipt, dismissed draft, refund approval and 90.50 INR net. The simulator has no provider cancellation outcome. |
| 12 | Windows financial acceptance | VERIFIED WITH LIMITATIONS | Installed WebView2 payment, selection, receipt, refund, three independent roles, ledger, summary, settlement discrepancy resolution and virtual receipt. Six-role and settlement retests passed on 0.4.6. In-form MFA expiry needs coverage. |
| 13 | Web patient and doctor acceptance | PARTIAL | Patient booking, payment and receipt, doctor order, authorized report, denial and consent. Some actions use browser request context. Full history, consultation and prescription controls need coverage. |
| 14 | Web laboratory acceptance | PARTIAL | Reception, QC, assigned bench, correction, signing and refund approval. Staff and inventory browser coverage incomplete. |
| 15 | Actual Admin browser acceptance | VERIFIED WITH LIMITATIONS | adm27 confirmed approvals, grant controls and denied protected operations. The stale tab received 409. Self-suspension, a separate manager's suspension and session revocation attempts returned 403. SQL and restore confirmed actor, target, denial and live session. MFA used the browser request context. |
| 16 | Cross-platform clinical lifecycle | VERIFIED WITH LIMITATIONS | combo25 completed Android OTP through report correction, revocation, linked receipt and replay. Multiple drivers, fixture permissions, some direct requests and an earlier refund decision. |
| 17 | Financial consistency | VERIFIED WITH LIMITATIONS | Same order after process stop and one recorded payment. Separate three-actor finance test checked journal balance and settlement resolution. Local synthetic money only. |
| 18 | Tenant and branch isolation | VERIFIED WITH LIMITATIONS | Current-head RLS, two-lab and branch negatives, denied workspaces, cross-lab staff, suspension and consent tests. No claim of every denial through every UI. |
| 19 | Session security | VERIFIED WITH LIMITATIONS | Device storage, refresh replay, revocation, delayed receipt isolation, rejected scopes, MFA and installed logout. DPAPI round trip and tamper rejection, 300.047 s foreground lock and SQL revocation passed. A prior timer run timed out. OS sleep is unverified. |
| 20 | Network failure recovery | PARTIAL | Android recovered after restart and a lost capture response. Offline desktop and selected component errors covered. No complete client-by-client transport fault matrix. |
| 21 | Android stability | PARTIAL | Nine interactive probe launches succeeded. Two of three universal cold starts exceeded the Activity Manager wait before reaching the guard. No package ANR or crash in the trial window. |
| 22 | Windows stability | VERIFIED WITH LIMITATIONS | Installed launches and role transitions passed. One idle observation timed out, followed by a measured pass. No prolonged soak or controlled freeze benchmark. |
| 23 | Database restore | VERIFIED WITH LIMITATIONS | Linked snapshot replay passed for the same patient, branch, payment, refund, ledger, clinical rows, RLS and signed versions. Admin approval history was separately restored. |
| 24 | Artifact integrity | VERIFIED WITH LIMITATIONS | Four APKs and one AAB verified with the test signer. Three Windows builds hashed and installed unsigned. Only the universal APK and separate test drivers ran on the emulator. No store or ARM validation. |
| 25 | Physical device acceptance | NOT EXECUTED | Only the named x86_64 emulator was available. ARM libraries were inspected. |
| 26 | External provider acceptance | BLOCKED | No live provider approval or integration credentials in scope. |
| 27 | Production readiness | BLOCKED | No approved clinical SOPs, release signing, physical acceptance, independent security review or provider approval. |

The [workflow matrix](AAROGEN_NATIVE_ACCEPTANCE_001_WORKFLOW_MATRIX.md) indexes 211 screens and panels. It is a static inventory with selected runtime evidence. See [test commands](AAROGEN_NATIVE_ACCEPTANCE_001_TEST_REPORT.md), [performance](AAROGEN_NATIVE_ACCEPTANCE_001_PERFORMANCE.md), [defects](AAROGEN_NATIVE_ACCEPTANCE_001_DEFECT_REGISTER.md) and [artifact hashes](AAROGEN_NATIVE_ACCEPTANCE_001_ARTIFACTS.md). PROVIDER-CLOSURE-001 is conditional on further acceptance. No external onboarding has started.

## Reading the results

Of the 27 verdicts, 12 are VERIFIED WITH LIMITATIONS, 12 PARTIAL, one NOT EXECUTED and two BLOCKED. These are categories with different scopes. They do not give a percentage of product completion. The screen index has 50 entries with partial evidence and 161 without individual runtime acceptance.

For testing, select the versioned 0.4.6 Windows directory. The installable universal Android APK shows the configuration guard without an approved origin. The connected tests used temporary drivers on the isolated emulator. All downloadable artifacts are development builds.

## Connected evidence

Read [combo25 in the test report](AAROGEN_NATIVE_ACCEPTANCE_001_TEST_REPORT.md#accepted-connected-run--combo25) for the precise handoffs. The registered patient, assigned branch and order matched across clients. The two payment taps produced one posted payment, and the final Android receipt and two database checks gave 90.50 INR net. The original report remained intact when V2 was issued. The restored tenant retained both cryptographically verified reports. Cross-platform consistency of every displayed field, background delivery and all failure states remains unverified.
