# QA-FINAL-001 · Functional acceptance and handover

**22 December 2026 · PARTIAL · TEST ONLY. Production and distribution remain BLOCKED.** RELEASE-001 was partial. The 13 recorded artifacts and prior 1,722-entry source baseline were preserved and checked. No personal database, production infrastructure or physical clinical device was used. No professional approval is inferred from software tests.

## Reconciled evidence

The original 211 screens and panels are present. The count is 214 after separating access history and two dialogs. Supporting modules, projected endpoints and route aliases are not extra screens. A primary role is assigned once per row. Shared screens require additional permission permutations. No row establishes comprehensive verification. See the screen inventory for each source digest, browser observations and evidence pointers.

| application | Total | Verified with limitations | Partial | Failed | Not executed |
|---|---:|---:|---:|---:|---:|
| Android | 23 | 2 | 16 | 0 | 5 |
| Next | 124 | 1 | 123 | 0 | 0 |
| Vite | 55 | 7 | 40 | 0 | 8 |
| Windows | 12 | 6 | 6 | 0 | 0 |

| role | Total | Verified with limitations | Partial | Failed | Not executed |
|---|---:|---:|---:|---:|---:|
| Branch admin | 1 | 0 | 0 | 0 | 1 |
| Doctor | 30 | 0 | 29 | 0 | 1 |
| Lab admin | 11 | 0 | 11 | 0 | 0 |
| Lab owner | 2 | 1 | 0 | 0 | 1 |
| Lab shared | 22 | 6 | 13 | 0 | 3 |
| Pathologist | 9 | 0 | 8 | 0 | 1 |
| Patient | 39 | 7 | 31 | 0 | 1 |
| Phlebotomist | 2 | 0 | 2 | 0 | 0 |
| Platform admin | 29 | 0 | 29 | 0 | 0 |
| Printing-partner | 14 | 0 | 14 | 0 | 0 |
| Public / shared | 20 | 2 | 15 | 0 | 3 |
| Receptionist | 11 | 0 | 10 | 0 | 1 |
| Supplier | 14 | 0 | 14 | 0 | 0 |
| Technician | 8 | 0 | 8 | 0 | 0 |
| Technician / collection | 2 | 0 | 1 | 0 | 1 |

## Workflows

| Chain | Outcome and evidence | Limit |
|---|---|---|
| Q1 · Patient to released report | VERIFIED WITH LIMITATIONS. The combo run joined synthetic account verification and Health ID, Android reservation and payment, Windows reception, order, label and financial review, sample and gateway processing, QC and independent review, signed versions, receipt and patient PDF integrity. | Multiple test actors, ephemeral keys, virtual devices and synthetic policies. No single-client or live clinical claim. |
| Q2 · Doctor authorization | VERIFIED WITH LIMITATIONS. The test used fixture identities and synthetic professional approval, doctor order, patient consent and capsule, matching report digest, revocation and denied subsequent access. patientdevice checked approval, rejection and revocation through Android. | Registration or approval may be fixture-seeded. Repeat real onboarding and each expiry and suspension state per UI. |
| Q3 · Amendment | VERIFIED WITH LIMITATIONS. CLINICAL005, combo and operations covered protected V1, independent V2 review and signature, stale print denial, both authorized views and verification after recovery. | No real certificate or pathologist approval. |
| Q4 · Paid booking cancellation | PARTIAL. Confirmed cancellation, retry and prevention of clinical conversion passed. Check-in precedes invoicing and forbids cancellation. Paid refund, independent actors and reconciliation passed separately. | The requested single paid-then-cancel transition is unsupported. No financial or clinical control was changed. |
| Q5 · Home collection | VERIFIED WITH LIMITATIONS at API level. field exercised identity, assignment, collection, custody, handoff and receipt through an encrypted report on the same order, including a wrong-owner denial. Windows covered selected visit actions. | No complete home chain on every client or physical device. |

## Defects and safety

Seventeen confirmed defects in the tested scope. P0 0, P1 4, P2 13 and P3 0. All seventeen have scoped regression evidence. No confirmed unresolved P0 or P1 in that set. QF14 still requires independent review before clinical use. Preserve every stop condition for missing or expired QC, policy disposition, staff scope, revoked consent, invalid signatures, invalid state or unavailable protected services. The first gateway failure remains an intermittent incident. Follow the defect register and clinical safety report. Server-side controls and the redelivery and rollback cases were exercised on isolated PostgreSQL 18.4 with migration 0037_clinical_acceptance. No production schema, clinical configuration or release secret was changed.

## Service and test results

The five FastAPI projections contain 481 rows representing 352 distinct method and template pairs. Both Nest reads overlap these contracts. All 481 rows had at least one observation. Of 352 distinct pairs, 243 had a 2xx observation, 327 a 4xx and 218 both. Ten had 5xx responses in service-denial and fault cases. An observed status alone does not count as full API acceptance. The raw trace is limited to in-process response metadata. One local unmatched handler was excluded. All 130 extracted Vite endpoint templates have path matches. A template match does not establish method, body, session or permission correctness. The five reused integration reads preserve the original dependencies. No sandbox workflow was mounted in production.

The independent test layers include Flutter host checks, separate Android integration invocations, installed Tauri, Next and Vite, restricted Nest and FastAPI services, PostgreSQL and synthetic device adapters. The recorded attempts include deliberate red cases and reruns. Consult TEST_REPORT for the exact commands, per-run durations, pass, fail, skip and deselection counts. Several wrappers also run child tests. Summing rows would double-count tests.

- Authentication exercised 224 Python checks, one diagnostic and 32 Nest cases with 46 profile skips. Dedicated profiles included 98 vault, 32 Android account and 11 notification checks. Flutter host tests passed 85 with two skips. The Android combo ran six native checks plus a host scenario. The picker and restart profile ran two native tests plus the host scenario.
- Desktop passed five frontend and ten Rust tests. The installed client completed three GUI cases and separate operations and combined runs. The synthetic gateway unit and integration runs passed 14 and 9 respectively after the setup retry. The separate lab suite passed 11. Security, clinical orders and corrections passed 8, 1 and 3 cases in their dedicated profiles.
- Next passed its build, TypeScript, lint and five crypto tests. The R2 integration suite passed 71 with one skipped live Redis test. The outage denial test still ran. The workload backup and restore and journal balance results are in CLINICAL_SAFETY.
- Vite passed 88 tests on the separate rerun with app typecheck, lint and three builds. The roles2 Chromium test exercised the corrected laboratory source with separate DRAFT and APPROVE actors. Runtime file names and decompressed bytes of both the PHR and standard R3 archives matched their R2 counterparts. The ZIP digests differ. The R3 lab archive passed CRC and inclusion of the QC denial display was checked. Its role test used the lab002 development server.
- The ledger covers 105 invocations with 91 zero exits and 14 nonzero exits, including deliberate reproductions. vfull3 missed two doctor DOM targets. vfull4 passed all 88 with unchanged security assertions and timing. Monitor the intermittent waits. Original attempts remain visible. The missing Redis executable, off-device acceptance and restricted release dependencies remain unresolved.

## Artifacts and reproducibility

The local root is `D:/AarogenDev/hp-local/`. The table uses paths relative to `qa-final-001/packages/`. All are TEST ONLY. The earlier candidate ZIPs stay separate from the accepted outputs. Use the original 13-entry release manifest only for RELEASE-001.

| Archive | Bytes | SHA-256 |
|---|---:|---|
| AAROGEN-Next-0.1.0-QA-FINAL-001-TEST-ONLY.zip | 22074469 | 7f176c18cf3ef95cfc1b86116ce30f26b3d2f2a5c598cdf0bf9461476ecfe4e1 |
| AAROGEN-Vite-0.1.0-QA-FINAL-001-PHR-R3-TEST-ONLY.zip | 837781 | 1be564323ee514c73dc4cd419b41d1601229f9a5224cba9c42e5f5dfd3812567 |
| AAROGEN-Vite-0.1.0-QA-FINAL-001-STANDARD-R3-TEST-ONLY.zip | 837785 | 1440b9fff8c45d38ed3b8b35a5cf7fb78c3de4af062dda79a5c9eb953fca567e |
| AAROGEN-Vite-0.1.0-QA-FINAL-001-LAB-R3-TEST-ONLY.zip | 850882 | 046d0ce1f69a101dccf549bd52eabbc412174d14c206573da964b45ffe0464af |

- Clean source at `AAROGEN-QA-FINAL-001-source.zip` and digest at `AAROGEN-QA-FINAL-001-source.zip.sha256`. The source contains its own report so the final digest is detached.
- Evidence at `qa-final-001/AAROGEN-QA-FINAL-001-evidence.zip` with all sixteen documents, the run ledger, API observations, route list and exact source-delta.json. Use `qa-final-001/SHA256SUMS.txt` for the set. No dependency caches, local service credentials, test mailbox, raw logs, private keys or patient traffic belong in the archive.
- The inventory, API and test scripts are scripts/qa_final001_screens.py, qa_final001_api.py and qa_final001_report.py. The final export uses scripts/qa_final001_export.py with the local root, the existing source filter and a byte-pinned exception for the reviewed CSV. Use new output paths on subsequent milestones. Changing the source or matrix invalidates the export.
- No Android or Windows release source changed. The temporary emulator driver and installed Windows identities are recorded in the respective platform reports. No new production executable or production signing materials were generated.

## Required follow-up

Read the role, platform, safety, defect and remaining-work reports together. Missing sessions, synthetic control values, route responses, browser headings and unit tests must never be interpreted as live authorization. The next proposed milestone is QA-FINAL-002 for protected screen acceptance, physical devices and independent clinical review. Do not activate external providers, payments, clinical release or distribution.
