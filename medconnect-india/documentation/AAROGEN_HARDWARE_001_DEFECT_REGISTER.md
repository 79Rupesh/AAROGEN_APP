# HARDWARE-001 · Defects and remaining limitations

21 December 2026 · TEST ONLY. See the [test report](AAROGEN_HARDWARE_001_TEST_REPORT.md) for commands and outcomes.

| ID | Finding | Handling and evidence |
|---|---|---|
| HW01 | Legacy synthetic frames omit explicit order and observation status | Added opt-in ordered profiles. Reject inconsistent order, missing fields, unsupported status, malformed numerics and duplicate codes. Keep the two legacy profiles narrow and barcode-bound. |
| HW02 | An older mapping could appear valid if the newer catalog match fell away | Select the most recent approved version before catalog validation. Revalidate at entry. Stale results are blocked with 409. |
| HW03 | Replacing the current verification key alone did not retain retired fingerprints | Migration 0035 backfills current fingerprints and records new ones with a trigger, uniqueness and forced RLS. Reuse rejected. Pre-migration retired keys cannot be reconstructed. |
| HW04 | Retrying indefinitely or repeatedly crashing could leave work cycling forever | Bound attempts including expired leases. Retain encrypted holds. Reject malformed, unsigned and unrelated ACKs. Explicit recovery only. |
| HW05 | A new local credential could strand pending ciphertext | Same-route DPAPI rotation carries the existing queue key into a new create-only envelope. Old generation retained. Cross-user recovery and enterprise ACL review remain external. |
| HW06 | Earlier label proof lacked a linear barcode and multiple pending previews could duplicate a first job | Added Code 128 alongside QR and text. Serialize and recheck current digest and reprint intent on submit. PNG row compared to encoding. One first submission succeeds, the other fails. |
| HW07 | Booking and refund proofs were unavailable. Receipts needed explicit association checks | Limit to matching branch, booking, invoice and posted payment or completed refund. No amount accepted from IPC. Unpaid receipt denied. |
| HW08 | Limited device and queue state, input focus and repeated scanning feedback | Added branch-scoped monitor, mapping state and provenance, bounded paste guard, focus recovery and duplicate feedback. No shell, arbitrary path or device control added. |
| HW09 | Backup comparison omitted parts of the gateway record | Added machine, key history, mapping, receipt and print jobs to the synthetic restore comparison. |
| HW10 | First new process replay test still expected the original two duplicates | gate3 observed four with one result. The assertion now counts two concurrent duplicates plus two explicit process restarts for HL7-TEST-2 only. No application behavior changed for that correction. |
| HW11 | Restricted notification worker queried users directly and treated device IDs like account IDs | New 0036 function rechecks active lease, job, notice, destination, account, role, preference and push session just before submission. Direct user table read remains denied. All 11 Android notification tests passed including forged references and deactivation after claim. |
| HW12 | Test applications share the fixed loopback TLS origin | A bounded test-only bind check waits for an occupied port to become available. Existing processes, origin, trust configuration and production settings are untouched. |

| HW13 | After rejection, the old staged frame could appear against the reused result ID | Recheck sample barcode, order, parameter and unentered receipt state before displaying a reading. The original value stays encrypted and unentered. The old barcode cannot be printed or used for new ingestion. No automatic reassignment to another sample is permitted. |
| HW14 | A legacy provider test supplied a job object for an authorization result | Separate claim, authorization and completion rows. Invalid provider replies are retried as failures. Missing, false and malformed authorization block submission before transport. |

## Open dependencies

The TEST ONLY monitor carries a last-contact snapshot and bounded lists. It has no live hardware health probe. Retained invalid or held frames require authorized investigation. Where a sample was rejected after staging, its reserved result slot remains protected against overwrite. Reconciliation or replacement of that existing reservation requires a separately approved workflow. No arbitrary quarantine promotion exists. The local machine owner must protect the DPAPI profile and control access to storage. No real-world devices, external clinics, production secrets, signing distribution, commercial capacity or physical Android acceptance are covered. Physical compatibility, professional mapping review, SOPs, QC approval, privacy governance and independent release authorization remain BLOCKED.
