# AAROGEN HARDWARE-001 · Laboratory gateway and synthetic acceptance

21 December 2026 · TEST ONLY · **Production BLOCKED**

**Synthetic software verdict — VERIFIED WITH LIMITATIONS.** Of 30 decisions, 11 are VERIFIED, 14 VERIFIED WITH LIMITATIONS and 5 BLOCKED.

The existing Python gateway, TEST ONLY FastAPI booking service and Tauri client were extended in place. No physical device was connected, operated, calibrated or purchased. No clinical criteria, provider credentials or production activation were added.

## Baseline and changes

Repository `C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india`. The starting checkout at `c95153b` included work in progress. The checkpoint and GATEWAY-002, DESKTOP-002, CORE-INTEGRITY-0034, NATIVE-ACCEPTANCE-001, PROVIDER-CLOSURE-001, STAGING-001 and SECURITY-004 material were used as history. See [fresh checks](AAROGEN_HARDWARE_001_TEST_REPORT.md). Prior evidence does not grant clinical or equipment approval.

| Component | Entry classification | Current implementation and boundary |
|---|---|---|
| Formats and parser | Partial | `lab-gateway/aarogen_gateway/protocol.py` keeps two legacy profiles, adds two order-bound profiles and typed provenance. General vendor interoperability externally blocked. |
| Device identity and credential management | Implemented, registry partial | `identity.py` keeps current-user DPAPI. `backend/app/booking/gateway.py` binds an enrollment to a lab, site and approved analyzer. Adds TEST ONLY metadata, credential history and status. |
| Lab and branch scope | Implemented | Session authorization, role and quality capabilities, signed route, verified registration, current binding and forced database RLS. No machine login to patient APIs. |
| Sample association and mapping | Partial | Receipt, assigned order, current sample state and exact observation, version and unit required. Recheck before technician entry. The source frame is encrypted with authenticated context. |
| Local queue and retry | Implemented, automatic retry bound missing | `delivery.py` keeps encrypted SQLite outbox, leases, retry delay and signed ACK. Adds attempt ceiling, retained holds, stricter ACK validation and operator retry. |
| Backend ingestion, quarantine and audit | Implemented, visibility partial | Authenticated messages stage atomically or retain quarantine reason. Duplicate delivery increments evidence. Authorized dismissal cannot promote to a result. Role-bound review and G2 audit events remain mandatory. |
| Simulator | Partial | `simulator.py` adds deterministic offline examples. Scope, recovery and transport faults use the test harness. No hardware listener. |
| Desktop and worklist | Partial | `apps/desktop/src-tauri/src/commands.rs`, `src/main.tsx` and `src/operations.tsx` project status, contact, reasons, queue snapshots and mapped results. Only explicit authenticated actions are exposed. |
| Virtual printing | Partial | `backend/app/booking/virtual_print.py` renders in memory with a fixed document allowlist, actor and session checks, preview expiry and audit. No arbitrary paths or spooler. A report proof identifies the signed version without printing clinical content. |
| Physical and professional acceptance | Externally blocked | See [compatibility](AAROGEN_HARDWARE_001_COMPATIBILITY_REGISTER.md) and [professional approvals](AAROGEN_HARDWARE_001_PROFESSIONAL_APPROVAL_REGISTER.md). |

Migration `backend/alembic/versions/0035_hardware_001.py` follows `0034_core_integrity_0034`. It adds display metadata and protected key history. Existing revisions remain intact. The supported empty rollback path was exercised on disposable databases. A rollback with new metadata, ordered profiles or retired key evidence deliberately refuses destructive downgrade. No claim of a populated production rollback.

The subsequent notification regression exposed an independent worker authorization defect. The new head `backend/alembic/versions/0036_notice_dispatch.py` adds a fixed-search-path check for a live lease. Both test provisioning paths grant only execution of this additional function to the existing worker. Its account and device checks return a boolean. The worker receives no user table access. Downgrade removes this function and requires the corresponding worker version.

The material limitations and test corrections are in the [defect register](AAROGEN_HARDWARE_001_DEFECT_REGISTER.md). Next milestone is **CLINICAL-ACCEPTANCE-001** for clinical governance, operational SOP readiness, privacy review and qualified professional approval.

## Separate verdicts

These verdicts describe the isolated software runs. Hardware, governance and production each require their own decision.

| # | Area | Verdict | Evidence and boundary |
|---:|---|---|---|
| 1 | Previous milestone prerequisites | VERIFIED WITH LIMITATIONS | Re-exercised affected components. Historical schema skips and missing live redis-server recorded separately. |
| 2 | Gateway architecture | VERIFIED WITH LIMITATIONS | Existing gateway and branch-scoped FastAPI service. TEST ONLY transport and roster. |
| 3 | ASTM parser | VERIFIED WITH LIMITATIONS | Two documented synthetic profiles only. |
| 4 | HL7 parser | VERIFIED WITH LIMITATIONS | Two documented synthetic profiles only. |
| 5 | Device registry | VERIFIED WITH LIMITATIONS | Binding, metadata, inactive state, mapping history and last contact. No real devices. |
| 6 | Gateway credential security | VERIFIED WITH LIMITATIONS | DPAPI, scope, rotation, retired key history, expiry and revocation. Enterprise host controls outstanding. |
| 7 | Laboratory isolation | VERIFIED | Signed route, distinct fixtures and restricted role negative checks. |
| 8 | Branch isolation | VERIFIED | Cross-site registration, monitor, submission, print and RLS denials. |
| 9 | Sample association | VERIFIED WITH LIMITATIONS | Receipt, sample state, order, rejection and assignment checks. A post-staging rejection preserves the old slot and blocks reuse pending reconciliation. |
| 10 | Test mapping | VERIFIED WITH LIMITATIONS | Latest approved mapping, exact code and unit, historical preservation. Clinical approval absent. |
| 11 | Encrypted queue | VERIFIED | Payload encryption, transaction rollback, corruption refusal, capacity and DPAPI recovery. |
| 12 | Retry and restart recovery | VERIFIED WITH LIMITATIONS | Timed leases, bounded retries, held recovery, simulated lost responses and fresh backend processes. No full host outage trial. |
| 13 | Duplicate prevention | VERIFIED | Concurrent duplicate and process replay produced one work item. Conflicting identity quarantined. |
| 14 | Quarantine | VERIFIED | Reason, device, branch, timestamp and mapping status. Dismissal cannot release. |
| 15 | Simulated QR input | VERIFIED | Card envelope accepted, URL and unrecognized fields refused. Expired session, missing session and other branch denied. |
| 16 | Simulated barcode input | VERIFIED | Verified label reference, negative lookup, focus return, duplicate Enter and oversized paste. |
| 17 | Virtual label printing | VERIFIED | PNG, text, Code 128 pixels, QR region, explicit reprint and audit. |
| 18 | Virtual receipt printing | VERIFIED | Booking, invoice, captured payment and completed refund. Negative unpaid check. |
| 19 | Windows gateway integration | VERIFIED WITH LIMITATIONS | Installed 0.4.7 WebView, approved roles and scoped IPC. Snapshot status only. Unsigned debug distribution. |
| 20 | Technician review | VERIFIED | Assigned receipt, explicit entry and review. No automatic promotion. |
| 21 | QC enforcement | VERIFIED WITH LIMITATIONS | Synthetic policy, missing QC denial and successful reviewed path. No clinical SOP supplied. |
| 22 | Authorized report signing | VERIFIED WITH LIMITATIONS | Browser-only signing and Ed25519 verification with test identities. |
| 23 | Report correction | VERIFIED | V1 preserved, independent V2 signature and ciphertext, stale print denial and recall coverage. |
| 24 | Synthetic end-to-end acceptance | VERIFIED WITH LIMITATIONS | One connected synthetic lifecycle using seeded patient, emulator, installed Windows app and Chromium. |
| 25 | Physical analyzer acceptance | BLOCKED | No manufacturer evidence or qualified assessment. |
| 26 | Physical scanner acceptance | BLOCKED | Simulated events only. |
| 27 | Physical printer acceptance | BLOCKED | In-memory proofs only. |
| 28 | Clinical validation | BLOCKED | Requires independent professional review. |
| 29 | Artifact integrity | VERIFIED WITH LIMITATIONS | Hashes, archive checks, version and installation verified. Unsigned Windows builds. |
| 30 | Production readiness | BLOCKED | Clinical, privacy, physical, provider and release approvals outstanding. |
