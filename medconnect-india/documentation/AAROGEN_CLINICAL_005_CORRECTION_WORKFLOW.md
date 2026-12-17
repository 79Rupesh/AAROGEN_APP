# Staff workflow | TEST ONLY

Select a named released case in **Load correction work**. Check its version, reference and original observation. A technician enters category, reason and optional supporting context. A repeated request with the same ID and identical fingerprint is idempotent while open. Another active request is refused.

| Action | Required stage | New stage | Responsible actor |
|---|---|---|---|
| REQUEST | Issued, rejected or previously released | REQUESTED | Named processor |
| CLARIFY | REQUESTED or SUBMITTED | CLARIFY | Independent reviewer |
| ANSWER | CLARIFY | REQUESTED | Original author |
| ACCEPT | REQUESTED | ACCEPTED | Independent reviewer |
| REJECT | REQUESTED, ACCEPTED, SUBMITTED, APPROVED or PREPARED | REJECTED | Reviewer, except identity hold |
| SAVE | ACCEPTED or DRAFT | DRAFT | Original author, explicitly confirmed |
| SUBMIT | DRAFT | SUBMITTED | Original author |
| APPROVE | SUBMITTED | APPROVED | Assigned reviewer after QC |
| PREPARE | APPROVED or PREPARED | PREPARED | Approving signer, new challenge |
| RELEASE | PREPARED | RELEASED | Approving signer at the approved workstation |
| WITHDRAW | ACCEPTED recall | WITHDRAWN | Independent reviewer |

Review history contains actor, version, reason and proposed changes. Administrative addenda cannot modify result fields. Clinical changes require an explicit value and reviewed flag. No patient reassignment, analyzer selection, unit replacement, range override, automatic interpretation or automated diagnosis is offered. The next draft starts with the previously published corrections. A failed transition requires a fresh view of the current case. The comparison view is bounded to 200 recent events. The ledger retains older events.
