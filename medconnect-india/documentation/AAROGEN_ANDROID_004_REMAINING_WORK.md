# ANDROID-004 | Open work and activation boundaries

The Android application uses live FastAPI permissions and supports the approved subset of the clinical contracts. The following limitations apply even if the local debug APK is successfully installed.

| Area | Status | Required work |
| --- | --- | --- |
| Doctor scheduling | MISSING | CLINICAL-004 needs a doctor calendar, appointments, availability and rescheduling rules separate from laboratory slots. |
| Drafts, versioning and amendments | MISSING | Add server-side revision ownership, concurrent update checks, immutable finalization, signed amendments and an audited review process. |
| Prescription records | PARTIAL | Only unsigned clinician-entered entries are available. |
| Digitally signed prescriptions | BLOCKED | Approve professional signing authority, signing key lifecycle, issuance, verification, document format and amendment governance. No pathologist credentials may be reused. |
| Diagnosis catalog | MISSING | The clinician may enter a diagnosis and code. A reviewed and versioned terminology source is required for suggestions. |
| Doctor QR | BLOCKED | The current resolver requires staff privileges. A reviewed doctor identity resolution contract is required. Scanning must never grant consent. |
| Patient-uploaded documents | BLOCKED for laboratory-only consent | Require an independently authorized PHR recipient, scope and key-sharing contract. |
| Notifications | PARTIAL | Authenticated consent events are available. Push, SMS and email delivery need provider acceptance. |
| Professional details | PARTIAL | Qualification, verified changes to registration and live external registry acceptance remain open. |
| Doctor key rotation | PARTIAL | Existing web/server key lifecycle retained. Native first enrollment and compatible encrypted backups are distinct from approved replacement, recovery and capsule reissue. |
| Clinical data on device | PARTIAL | No offline access. Existing screens periodically revalidate grants. Previously seen information and manually transferred encrypted exports cannot be remotely erased. |
| Pagination | PARTIAL | Clinical pages use server offsets. Report metadata and authorized grants use existing list contracts. The current branch selector uses the first 25 eligible sites and the recent order list is limited to 50 per grant. |
| Device and accessibility | NOT EXECUTED on physical hardware | Verify hardware-backed storage, biometric and device posture policy, system picker, process death, assistive technology, camera restrictions, large screens and landscape on authorized devices. |
| Production | BLOCKED | Independent assessment, privileged MFA acceptance, Redis infrastructure, approved production TLS pins, live identity delivery, managed KMS, private object storage, malware scanning, restore rehearsal, physical acceptance, actual lab-approved QC SOPs and privacy/operational review are outstanding. |

## Handoff for Codex and Antigravity

Use the latest ANDROID-004 section in AAROGEN_DEVELOPMENT_CHECKPOINT.md and compare the test, APK and end-to-end reports before changing release status. Retain the previous signed debug artifacts. All laboratory quality values used during this rehearsal are synthetic and TEST ONLY. No production credentials or clinical configuration have been approved in this milestone.

The next clinical contract milestone is CLINICAL-004. Its first task is to agree the server-owned consultation lifecycle and prescription signing requirements with authorized clinical reviewers. No implementation of that separate milestone was started.


## Device performance

**PARTIAL** on the test emulator. Display took 20.598 to 31.206 seconds on three cold debug starts. The installed flow succeeded after Android's wait timeout. Profile startup under representative load and on approved Android hardware. No release-performance verdict is available.
