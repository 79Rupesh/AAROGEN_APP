# AAROGEN ANDROID-005 | Closure | 12 December 2026

This milestone extends the existing Flutter application and the isolated FastAPI service. All workflow data was synthetic. Production remains blocked.

## Decision register

| Scope | Verdict | Evidence boundary |
| --- | --- | --- |
| Software implementation | VERIFIED WITH LIMITATIONS | Six scoped workspaces and supported booking, billing, field, bench, QC and professional visibility. Some operational features and all vendor integrations remain open |
| Security verification | PARTIAL | Actual restricted-role, negative, replay, consent, cryptographic and device checks. Hosted scanning, independent assessment and production controls unverified |
| Clinical sandbox acceptance | VERIFIED WITH LIMITATIONS | TEST ONLY browser workstation release plus same-report patient and doctor Android acceptance. No real-world clinical validation |
| Android emulator acceptance | VERIFIED WITH LIMITATIONS | Device integration and a separately installed debug build. Initial launch was slow. Full touch traversal of all staff forms is outstanding |
| Physical device acceptance | NOT EXECUTED | No authorized physical test device |
| Production release | BLOCKED | No clinical activation, publication or release signing |

## A through Z

| Ref | Outcome | Detail |
| --- | --- | --- |
| A | CLINICAL-004 original launch reached a configuration error. Updated Android source passed clinical acceptance with real server and database calls. Some actions used repository methods. Full Vite authoring is outstanding | [Acceptance](AAROGEN_ANDROID_005_E2E_REPORT.md) |
| B | Prior application and artifacts preserved. Shared working tree retained | [Audit](AAROGEN_ANDROID_005_AUDIT.md) |
| C | Argon2id, replay, session, MFA, RLS, rate-limit and mobile checks exercised. No hosted deployment proof | [Security gate](AAROGEN_ANDROID_005_SECURITY_GATE.md) |
| D | Existing protected routing, Material UI, translations, request cancellation and shared auth | [Architecture](AAROGEN_ANDROID_005_ARCHITECTURE.md) |
| E | Owner directory, pending application, roster, offer pricing, published metrics and inventory read | [Owner](AAROGEN_ANDROID_005_LAB_OWNER.md) |
| F | Explicit delegated branch grants, roster, named handoffs and restricted void | [Branch admin](AAROGEN_ANDROID_005_BRANCH_ADMIN.md) |
| G | Branch queue, order-linked check-in, branch collection and billing actions | [Reception](AAROGEN_ANDROID_005_RECEPTIONIST.md) |
| H | Assigned visits, limited address visibility, collection and handoff | [Phlebotomist](AAROGEN_ANDROID_005_PHLEBOTOMIST.md) |
| I | Named bench tasks, receipt, rejection, source-attributed entry and technical review | [Technician](AAROGEN_ANDROID_005_TECHNICIAN.md) |
| J | Professional task metadata, protected clinical details and workstation boundary | [Pathologist](AAROGEN_ANDROID_005_PATHOLOGIST.md) |
| K | Permanent ID, restricted QR decoding, no automatic history authorization. Camera hardware pending | [API matrix](AAROGEN_ANDROID_005_API_MATRIX.md) |
| L | Server-priced reservation, idempotent conversion, invoice, cash ledger and unpaid branch void. No provider transactions | [Billing](AAROGEN_ANDROID_005_BILLING.md) |
| M | Identity, sample, order and named handoff stay linked | [Specimen workflow](AAROGEN_ANDROID_005_SAMPLE_WORKFLOW.md) |
| N | Assigned delivery window and post-handoff denial tested | [Field workflow](AAROGEN_ANDROID_005_PHLEBOTOMIST.md) |
| O | Branch-bound controls and policy version display, server review and release decisions. No real analyzer | [Quality](AAROGEN_ANDROID_005_QC_INTEGRATION.md) |
| P | Mobile lab signing unavailable. Separate workstation release and doctor prescription keys | [Report security](AAROGEN_ANDROID_005_REPORT_SECURITY.md) |
| Q | Patient and doctor opened the same laboratory PDF. Consent withdrawal blocked further access | [Device and browser evidence](AAROGEN_ANDROID_005_E2E_REPORT.md) |
| R | Staff factor checks, current session and branch checks, guarded QR, prescription integrity checks and archive exclusions | [Findings](AAROGEN_ANDROID_005_SECURITY_GATE.md) |
| S | No new migration. Existing 0026_clinical_004 head preserved. Disposable migration and preservation checks passed | [Audit](AAROGEN_ANDROID_005_AUDIT.md) |
| T | AUTH-004 177 passed and 32 skipped, diagnostic 1, NestJS 32, branch 6, LAB-002 10, VAULT-002 98, clinical 1, Android accounts 30 and Vite 65. Separate runs overlap | [Commands and results](AAROGEN_ANDROID_005_TEST_REPORT.md) |
| U | Flutter analyzer clean. Unit and widget outcomes, account skips and dedicated runs recorded separately | [Flutter checks](AAROGEN_ANDROID_005_TEST_REPORT.md) |
| V | API 30 AVD, separate integration and installed artifact evidence. No physical acceptance | [E2E report](AAROGEN_ANDROID_005_E2E_REPORT.md) |
| W | apps/android/build/verified/AAROGEN-ANDROID-005-debug.apk, com.aarogen.health 0.6.0+7, 214055200 bytes, SHA-256 845729b0b6ebf24a8dd9ef0e41dad594a58308c975b516aec449f390772f1c17 | [Build and installed checks](AAROGEN_ANDROID_005_APK_BUILD.md) |
| X | Remaining clinical, hardware, operational and infrastructure work explicitly tracked | [Remaining work](AAROGEN_ANDROID_005_REMAINING_WORK.md) |
| Y | Phase updates and handoff retained alongside historical evidence | [Checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md) |
| Z | Recommended next milestone is CLINICAL-005 laboratory report correction and amendment governance. No implementation started | [Required capabilities](AAROGEN_ANDROID_005_REMAINING_WORK.md) |

The sanitized source archive is apps/android/build/verified/AAROGEN-ANDROID-005-source.zip. Its verification is independent of APK signing. The source ZIP does not contain the debug APK, isolated database, device fixture or working logs.
