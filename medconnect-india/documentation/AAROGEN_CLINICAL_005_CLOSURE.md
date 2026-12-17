# AAROGEN CLINICAL-005 closure | 12 December 2026

**TEST ONLY.** The sandbox supports authorized version correction, signing, retrieval and withdrawal. Live clinical activation remains blocked.

| Area | Verdict | Scope |
|---|---|---|
| Software implementation | VERIFIED WITH LIMITATIONS | Versioned laboratory workflow with isolated governance, in-app events and PostgreSQL storage. Legacy reports without sealed provenance cannot be amended. |
| Security verification | VERIFIED WITH LIMITATIONS | Restricted-role RLS, authorization, concurrency, cryptographic and session tests. No independent production assessment. |
| Clinical sandbox acceptance | VERIFIED WITH LIMITATIONS | Synthetic V1 to V2 and separate withdrawal and identity cases. No professional validation. |
| Android UI acceptance | VERIFIED WITH LIMITATIONS | Emulator login, staff controls, Doctor views, verified PDFs and cleanup. New form taps covered by widget tests. The synchronized request used the live repository. |
| Physical-device acceptance | NOT EXECUTED | No authorized physical device was connected. |
| Production readiness | BLOCKED | SOPs, infrastructure, independent reviews and release authorization remain open. |

## A through Z

| Ref | Finding and evidence |
|---|---|
| A | [Repository audit](AAROGEN_CLINICAL_005_AUDIT.md) found existing signed envelopes, QC decisions, staff work, recipient vaults and an incomplete post-issue path. Shared changes preserved. |
| B | ANDROID-005 com.aarogen.health 0.6.0+7 was checked with aapt, SHA-256 and debug signature verification. The 11 earlier APKs remain present. |
| C | Existing sessions, tenant RLS, MFA, branch permissions, consent, workstation and enrolled key requirements remain in place. [Security](AAROGEN_CLINICAL_005_SECURITY.md). |
| D | [Governance](AAROGEN_CLINICAL_005_GOVERNANCE.md) confines decisions to synthetic cases. Real professional authority and policies remain pending. |
| E | Issued state stays immutable. CURRENT, SUPERSEDED, WITHDRAWN and ON_HOLD are projected onto authorized history. [Versioning](AAROGEN_CLINICAL_005_REPORT_VERSIONING.md). |
| F | An assigned processor supplies source UUID, version, digest, category and reason. Requests support duplicate handling, clarification and rejection. [Routes](AAROGEN_CLINICAL_005_API_MATRIX.md). |
| G | The append-only draft retains original IDs, reviewer history and proposed changes. Unpublished revisions remain private. [Transitions](AAROGEN_CLINICAL_005_CORRECTION_WORKFLOW.md). |
| H | Transaction locking, revision checks and uniqueness ensure one current version. Competing saves and releases each returned one success and one 409. |
| I | [QC](AAROGEN_CLINICAL_005_QC_REVALIDATION.md) rechecked evidence at approval, preparation and publication. Missing control evidence denied approval. Each issued version retained its decision. |
| J | Separate V2 PDF with amendment notice, original and prior references, attribution and issue time. Actual decryption and rendering verified. Unsupported amendment glyphs fail closed. |
| K | The authorized workstation signed V2 with the enrolled pathologist key. Missing workstation, expired step-up and technician release were refused. |
| L | [Signature binding](AAROGEN_CLINICAL_005_SIGNATURE_SECURITY.md) covers the PDF hash, lineage, key, patient public key and issuance context. Invalid digest, key, replay and wrong version checks passed. |
| M | Separate PostgreSQL encrypted objects, fresh AES-GCM keys and nonces, patient and individually authorized Doctor wrapping. Server-side generation involves plaintext in memory. |
| N | Failure inserting a capsule rolled back publication. The database atomically stored the signed version, evidence, component events and audit. No external storage acceptance claimed. |
| O | V1 digest, signature, ciphertext, nonce and patient capsule matched after V2. Restricted writes and deletes failed with SQLSTATE 42501. |
| P | [Withdrawal](AAROGEN_CLINICAL_005_WITHDRAWAL_POLICY.md) requires an independent reasoned decision. The sandbox blocks fallback and reactivation. A suspected identity error immediately holds the family. |
| Q | Patient Android rendered and cleared V1 and V2. The authorized version list identifies corrected and historical reports. |
| R | Doctor Android opened both with separate capsules. Wrong source was denied. Consent revocation blocked further retrieval. |
| S | Technician request, draft and submit controls, limited admin counts and Pathologist assignment status are in [Flutter](AAROGEN_CLINICAL_005_ANDROID_INTEGRATION.md). No mobile laboratory signing. |
| T | [Vite workstation](AAROGEN_CLINICAL_005_WEB_INTEGRATION.md) completed the browser workflow. Next.js recipient compatibility was checked by typecheck and lint. |
| U | [Migration 0027](AAROGEN_CLINICAL_005_DATABASE.md) follows 0026. Empty downgrade and re-upgrade preserved the prior snapshot and binding. No production DDL was executed. |
| V | Cross-patient, site, laboratory, actor, missing MFA, retired session, missing consent, audit and restricted database checks executed. Recipient feed revocation was checked directly via FastAPI. |
| W | [Regression evidence](AAROGEN_CLINICAL_005_TEST_REPORT.md) and [synchronized emulator run](AAROGEN_CLINICAL_005_E2E_REPORT.md) separate mocked, integration and installed-package scope. |
| X | [Debug APK](AAROGEN_CLINICAL_005_APK_BUILD.md) com.aarogen.health 0.7.0+8, 214086217 bytes. SHA-256 `ED244BB7D1031DD43198D1A53DB8A6B94F491238523DC9F9B631BD9145DBFF98`. Debug v2 signature and installed copy verified. Cold start needed a second check. |
| Y | [Remaining blockers](AAROGEN_CLINICAL_005_REMAINING_WORK.md) include clinical approvals, reviewed fonts, hosted controls, backup, physical devices, provider delivery, privacy and legal review. See the [checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md). |
| Z | Recommend ANDROID-006 for authenticated notification handling and privacy-preserving refresh once the listed boundaries are reviewed. No next milestone or production deployment was started. |

## Local handoff

The APK and clean source ZIP are retained under `apps/android/build/verified/` with names `AAROGEN-CLINICAL-005-debug.apk` and `AAROGEN-CLINICAL-005-source.zip`. Rebuild the ZIP with `python scripts/export_clean_source.py --out apps/android/build/verified/AAROGEN-CLINICAL-005-source.zip` only when a new export is intended. The source archive excludes generated binaries. Verify its external checksum separately. The APK needs the matching local test services.
